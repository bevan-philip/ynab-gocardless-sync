import sqlite3
import tempfile
from contextlib import closing
from dataclasses import asdict, replace
from datetime import date
from pathlib import Path

import pytest
from alembic import command, op
from alembic.config import Config
from hypothesis import given, settings
from hypothesis import strategies as st
from sqlalchemy import create_engine
from sqlalchemy.exc import OperationalError

from tests.conftest import YNAB_A, YNAB_B, keep_files_in
from ynab_sync.errors import SyncError
from ynab_sync.ledger import ImportedTransaction, State
from ynab_sync.store import TransactionStore

TXN = ImportedTransaction("YNAB:-1000:2026-01-02:1", date(2026, 1, 2), -1000, "Shop", "id-1", "bank")


@pytest.fixture
def database(config_file):
    return config_file.parent / "transactions.db"


def contents(account=YNAB_A):
    return [asdict(t) for t in TransactionStore().load(account)]


def test_remembers_each_accounts_transactions():
    other = replace(TXN, bank_id=None, state=State.REMOVED)
    TransactionStore().save(YNAB_A, [TXN])
    TransactionStore().save(YNAB_B, [other])

    assert contents(YNAB_A) == [asdict(TXN)]
    assert contents(YNAB_B) == [asdict(other)]


def test_saving_again_updates_and_keeps_the_order():
    second = replace(TXN, import_id="YNAB:-1000:2026-01-02:2")
    renamed = replace(TXN, payee="Shop Ltd")
    TransactionStore().save(YNAB_A, [TXN, second])
    TransactionStore().save(YNAB_A, [renamed])

    assert contents() == [asdict(renamed), asdict(second)]


def test_failed_save_changes_nothing():
    TransactionStore().save(YNAB_A, [TXN])

    with pytest.raises(SyncError):
        TransactionStore().save(YNAB_A, [replace(TXN, amount=-1), replace(TXN, payee=None)])

    assert contents() == [asdict(TXN)]


def test_remembers_when_each_account_was_last_synced():
    start = date(2026, 1, 1)
    TransactionStore().record_sync(YNAB_A, start, date(2026, 2, 1))
    TransactionStore().record_sync(YNAB_A, start, date(2026, 2, 2))

    assert TransactionStore().last_sync(YNAB_A, start) == date(2026, 2, 2)
    assert TransactionStore().last_sync(YNAB_B, start) is None


def test_a_sync_with_another_start_date_does_not_count():
    TransactionStore().record_sync(YNAB_A, date(2026, 1, 1), date(2026, 2, 1))

    assert TransactionStore().last_sync(YNAB_A, date(2025, 12, 1)) is None


def test_database_is_private(database):
    TransactionStore().save(YNAB_A, [TXN])

    assert database.stat().st_mode & 0o777 == 0o600


# What databases looked like before Alembic, by their user_version
FIRST_VERSION = """
CREATE TABLE imported_transaction (
    ynab_account_id TEXT NOT NULL,
    import_id TEXT NOT NULL,
    date TEXT NOT NULL,
    amount INTEGER NOT NULL,
    payee TEXT NOT NULL,
    bank_id TEXT,
    bank_account_id TEXT NOT NULL,
    removed INTEGER NOT NULL,
    PRIMARY KEY (ynab_account_id, import_id)
) STRICT;
PRAGMA user_version = 1;
"""
SECOND_VERSION = f"""
{FIRST_VERSION}
ALTER TABLE imported_transaction ADD COLUMN replaced INTEGER NOT NULL DEFAULT 0;
PRAGMA user_version = 2;
"""


@pytest.mark.parametrize("version", [FIRST_VERSION, SECOND_VERSION])
def test_upgrades_databases_from_before_alembic(database, version):
    database.parent.mkdir()
    with closing(sqlite3.connect(database)) as db, db:
        db.executescript(version)
        db.execute(
            "INSERT INTO imported_transaction"
            " (ynab_account_id, import_id, date, amount, payee, bank_id, bank_account_id, removed)"
            " VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
            (YNAB_A, TXN.import_id, TXN.date.isoformat(), TXN.amount, TXN.payee, TXN.bank_id, TXN.bank_account_id, 0),
        )

    assert contents() == [asdict(TXN)]
    assert contents() == [asdict(TXN)]  # And it can be opened again


def test_upgrade_turns_the_flags_into_states(database):
    database.parent.mkdir()
    # By import_id, in an order that sorting by it would change
    flags = {"4": (0, 0), "3": (0, 1), "2": (1, 0), "1": (1, 1)}
    with closing(sqlite3.connect(database)) as db, db:
        db.executescript(SECOND_VERSION)
        db.executemany(
            "INSERT INTO imported_transaction VALUES (?, ?, '2026-01-02', -1000, 'Shop', NULL, 'bank', ?, ?)",
            [(YNAB_A, import_id, removed, replaced) for import_id, (removed, replaced) in flags.items()],
        )

    assert [(t.import_id, t.state) for t in TransactionStore().load(YNAB_A)] == [
        ("4", State.LIVE),
        ("3", State.SUPERSEDED),
        ("2", State.REMOVED),
        ("1", State.REMOVED),
    ]


def test_failed_upgrade_changes_nothing(database, monkeypatch):
    database.parent.mkdir()
    with closing(sqlite3.connect(database)) as db:
        db.executescript(FIRST_VERSION)
        before = list(db.iterdump())

    def add_then_fail(*args):
        add_column(*args)
        raise OperationalError("ALTER TABLE", {}, sqlite3.OperationalError("disk full"))

    add_column = op.add_column
    monkeypatch.setattr(op, "add_column", add_then_fail)
    with pytest.raises(SyncError, match="disk full"):
        contents()

    with closing(sqlite3.connect(database)) as db:
        assert list(db.iterdump()) == before
        assert db.execute("PRAGMA user_version").fetchone() == (1,)


def test_migrations_lead_to_the_current_tables(database):
    TransactionStore().load(YNAB_A)

    alembic = Config()
    alembic.set_main_option("script_location", "ynab_sync:migrations")
    with create_engine(f"sqlite:///{database}").connect() as connection:
        alembic.attributes["connection"] = connection
        command.check(alembic)  # Raises if a migration is missing


def test_unusable_databases_are_reported(database):
    TransactionStore().save(YNAB_A, [TXN])
    with closing(sqlite3.connect(database)) as db, db:
        db.execute("UPDATE alembic_version SET version_num = '9999'")
    with pytest.raises(SyncError, match="newer version"):
        contents()

    database.write_text("not a database" * 100)
    with pytest.raises(SyncError, match=r"Could not use .*: file is not a database$"):
        contents()


TRANSACTIONS = st.builds(
    ImportedTransaction,
    import_id=st.sampled_from(["1", "2", "3"]),  # So that some are saved again
    date=st.dates(),
    amount=st.integers(-(2**63), 2**63 - 1),
    payee=st.text(),
    bank_id=st.none() | st.text(),
    bank_account_id=st.text(),
    state=st.sampled_from(State),
)


@settings(deadline=None)  # Depends on the disk
@given(st.lists(st.tuples(st.sampled_from([YNAB_A, YNAB_B]), st.lists(TRANSACTIONS, max_size=4)), max_size=5))
def test_loads_what_was_last_saved(saves):
    expected = {YNAB_A: {}, YNAB_B: {}}  # Like the store, these keep the order of the first import
    with tempfile.TemporaryDirectory() as directory, pytest.MonkeyPatch.context() as monkeypatch:
        keep_files_in(monkeypatch, Path(directory))
        for account, transactions in saves:
            TransactionStore().save(account, transactions)
            expected[account] |= {t.import_id: asdict(t) for t in transactions}

        assert {account: contents(account) for account in expected} == {
            account: list(transactions.values()) for account, transactions in expected.items()
        }
