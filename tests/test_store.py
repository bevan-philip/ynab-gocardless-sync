import sqlite3
from dataclasses import asdict, replace
from datetime import date

import pytest

from tests.conftest import YNAB_A, YNAB_B
from ynab_sync.errors import SyncError
from ynab_sync.ledger import ImportedTransaction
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


def test_unusable_databases_are_reported(database):
    TransactionStore().save(YNAB_A, [TXN])
    with sqlite3.connect(database) as db:
        db.execute("PRAGMA user_version = 99")
    db.close()
    with pytest.raises(SyncError, match="newer version"):
        contents()

    database.write_text("not a database" * 100)
    with pytest.raises(SyncError, match="Could not use"):
        contents()
