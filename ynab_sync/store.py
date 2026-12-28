"""Remembers what was imported and when, between syncs, in a SQLite database."""

from collections.abc import Generator
from contextlib import contextmanager
from datetime import date
from functools import cached_property

from sqlalchemy import Engine, NullPool, create_engine, select, text
from sqlalchemy.exc import DBAPIError, SQLAlchemyError
from sqlalchemy.orm import Session

from . import config, migrations
from .errors import SyncError
from .ledger import ImportedTransaction
from .tables import AccountSyncRow, ImportedTransactionRow


class TransactionStore:
    """Keyed by YNAB account, because bank account ids can change on reconnecting."""

    def __init__(self) -> None:
        self._file = config.CONFIG_DIR / "transactions.db"

    def load(self, ynab_account_id: str) -> list[ImportedTransaction]:
        """Get everything imported into an account, oldest import first."""
        with self._transaction() as session:
            rows = session.scalars(
                select(ImportedTransactionRow)
                .where(ImportedTransactionRow.ynab_account_id == ynab_account_id)
                .order_by(text("rowid"))
            )
            return [
                ImportedTransaction(
                    import_id=row.import_id,
                    date=row.date,
                    amount=row.amount,
                    payee=row.payee,
                    bank_id=row.bank_id,
                    bank_account_id=row.bank_account_id,
                    state=row.state,
                )
                for row in rows
            ]

    def save(self, ynab_account_id: str, transactions: list[ImportedTransaction]) -> None:
        """Add or update an account's transactions, all or none of them."""
        with self._transaction() as session:
            for txn in transactions:
                session.merge(
                    ImportedTransactionRow(
                        ynab_account_id=ynab_account_id,
                        import_id=txn.import_id,
                        date=txn.date,
                        amount=txn.amount,
                        payee=txn.payee,
                        bank_id=txn.bank_id,
                        bank_account_id=txn.bank_account_id,
                        state=txn.state,
                    )
                )

    def last_sync(self, ynab_account_id: str, start_date: date) -> date | None:
        """Get when an account was last synced, or None if that was never, or with another start date."""
        with self._transaction() as session:
            row = session.get(AccountSyncRow, ynab_account_id)
            return row.last_sync if row and row.start_date == start_date else None

    def record_sync(self, ynab_account_id: str, start_date: date, day: date) -> None:
        """Remember that an account was synced on a day."""
        with self._transaction() as session:
            session.merge(AccountSyncRow(ynab_account_id=ynab_account_id, start_date=start_date, last_sync=day))

    @contextmanager
    def _transaction(self) -> Generator[Session]:
        """Commits at the end, or rolls back on an error."""
        try:
            with Session(self._engine) as session, session.begin():
                yield session
        except SQLAlchemyError as e:
            reason = e.orig if isinstance(e, DBAPIError) else e  # Without the SQL
            raise SyncError(f"Could not use {self._file}: {reason}") from e

    @cached_property
    def _engine(self) -> Engine:
        config.ensure_config_dir()
        self._file.touch(mode=0o600)  # SQLite would let others read it
        engine = create_engine(
            f"sqlite:///{self._file}",
            connect_args={"autocommit": False},  # Otherwise migrations are not part of the transaction
            hide_parameters=True,  # Tracebacks should not show the user's transactions
            poolclass=NullPool,
        )
        with engine.begin() as connection:
            migrations.upgrade(connection)
        return engine
