from datetime import date

from ynab_sync.ledger import reconcile
from ynab_sync.transactions import BankTransaction


def seen(day, amount=-2500, payee="Shop", bank_id=None):
    return BankTransaction(date(2026, 1, day), amount, payee, bank_id)


def sync(imported, *booked, account="bank", since=1):
    """Reconcile, and keep the result as a sync would."""
    changes = reconcile(imported, list(booked), account, date(2026, 1, since))
    imported += changes.new
    return changes


def test_import_ids_tell_identical_transactions_apart():
    changes = sync([], seen(2), seen(2), seen(3))

    assert [t.import_id for t in changes.new] == [
        "YNAB:-2500:2026-01-02:1",
        "YNAB:-2500:2026-01-02:2",
        "YNAB:-2500:2026-01-03:1",
    ]
