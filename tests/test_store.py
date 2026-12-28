import sqlite3
import tempfile
from dataclasses import asdict, replace
from datetime import date
from pathlib import Path

import pytest
from hypothesis import given, settings
from hypothesis import strategies as st

from tests.conftest import YNAB_A, YNAB_B, keep_files_in
from ynab_sync.errors import SyncError
from ynab_sync.ledger import ImportedTransaction
from ynab_sync.migrations import MIGRATIONS
from ynab_sync.store import TransactionStore

TXN = ImportedTransaction("YNAB:-1000:2026-01-02:1", date(2026, 1, 2), -1000, "Shop", "id-1", "bank")


@pytest.fixture
def database(config_file):
    return config_file.parent / "transactions.db"


def contents(account=YNAB_A):
    return [asdict(t) for t in TransactionStore().load(account)]


def test_remembers_each_accounts_transactions():
    other = replace(TXN, bank_id=None, removed=True)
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


def test_database_is_private(database):
    TransactionStore().save(YNAB_A, [TXN])

    assert database.stat().st_mode & 0o777 == 0o600


def test_upgrades_the_first_version(database):
    database.parent.mkdir()
    with sqlite3.connect(database) as db:
        db.executescript(f"{MIGRATIONS[0]} PRAGMA user_version = 1;")
        db.execute(
            "INSERT INTO imported_transaction VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
            (YNAB_A, TXN.import_id, TXN.date.isoformat(), TXN.amount, TXN.payee, TXN.bank_id, TXN.bank_account_id, 0),
        )
    db.close()

    assert contents() == [asdict(TXN)]


def test_unusable_databases_are_reported(database):
    TransactionStore().save(YNAB_A, [TXN])
    with sqlite3.connect(database) as db:
        db.execute("PRAGMA user_version = 99")
    db.close()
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
    removed=st.booleans(),
    replaced=st.booleans(),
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
