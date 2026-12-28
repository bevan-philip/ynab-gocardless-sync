"""Remembers which transactions were imported, between syncs, in a SQLite database."""

import sqlite3
from collections.abc import Generator
from contextlib import closing, contextmanager
from datetime import date

from . import config, migrations
from .errors import SyncError
from .ledger import ImportedTransaction


class TransactionStore:
    """Keyed by YNAB account, because bank account ids can change on reconnecting."""

    def __init__(self) -> None:
        self._file = config.CONFIG_DIR / "transactions.db"

    def load(self, ynab_account_id: str) -> list[ImportedTransaction]:
        """Get everything imported into an account, oldest import first."""
        with self._connect() as db:
            rows = db.execute(
                "SELECT import_id, date, amount, payee, bank_id, bank_account_id, removed, replaced"
                " FROM imported_transaction WHERE ynab_account_id = ? ORDER BY rowid",
                (ynab_account_id,),
            ).fetchall()
        return [
            ImportedTransaction(
                import_id=import_id,
                date=date.fromisoformat(booked_on),
                amount=amount,
                payee=payee,
                bank_id=bank_id,
                bank_account_id=bank_account_id,
                removed=bool(removed),
                replaced=bool(replaced),
            )
            for import_id, booked_on, amount, payee, bank_id, bank_account_id, removed, replaced in rows
        ]

    def save(self, ynab_account_id: str, transactions: list[ImportedTransaction]) -> None:
        """Add or update an account's transactions, all or none of them."""
        rows = [
            (
                ynab_account_id,
                txn.import_id,
                txn.date.isoformat(),
                txn.amount,
                txn.payee,
                txn.bank_id,
                txn.bank_account_id,
                int(txn.removed),
                int(txn.replaced),
            )
            for txn in transactions
        ]
        with self._connect() as db, db:  # The second one commits, or rolls back on an error
            db.executemany(
                "INSERT INTO imported_transaction VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)"
                " ON CONFLICT DO UPDATE SET date = excluded.date, amount = excluded.amount, payee = excluded.payee,"
                " bank_id = excluded.bank_id, bank_account_id = excluded.bank_account_id,"
                " removed = excluded.removed, replaced = excluded.replaced",
                rows,
            )

    @contextmanager
    def _connect(self) -> Generator[sqlite3.Connection]:
        try:
            config.ensure_config_dir()
            self._file.touch(mode=0o600)  # SQLite would let others read it
            with closing(sqlite3.connect(self._file)) as db:
                migrations.upgrade(db)
                yield db
        except sqlite3.Error as e:
            raise SyncError(f"Could not use {self._file}: {e}") from e
