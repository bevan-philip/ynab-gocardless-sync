from datetime import date

import pytest

from ynab_sync.ledger import Changes, reconcile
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


def test_a_new_twin_listed_first_does_not_take_over():
    imported = []
    sync(imported, seen(2, payee="Cafe"))

    changes = sync(imported, seen(2, payee="Bakery"), seen(2, payee="Cafe"))

    assert [(t.payee, t.import_id) for t in changes.new] == [("Bakery", "YNAB:-2500:2026-01-02:2")]


def test_the_same_id_is_the_same_transaction_under_another_name():
    imported = []
    sync(imported, seen(2, payee="Cafe", bank_id="1"))

    assert sync(imported, seen(2, payee="CAFE LTD LONDON", bank_id="1"), account="reconnected") == Changes()
    assert imported[0].payee == "CAFE LTD LONDON"


@pytest.mark.parametrize("payee", ["Cafe", "Bakery"])
def test_another_id_is_another_transaction(payee):
    imported = []
    sync(imported, seen(2, payee="Cafe", bank_id="1"))

    changes = sync(imported, seen(2, payee=payee, bank_id="2"))

    assert changes.withdrawn == imported[:1]
    assert [(t.payee, t.import_id) for t in changes.new] == [(payee, "YNAB:-2500:2026-01-02:2")]


@pytest.mark.parametrize(("before", "after"), [("1", None), (None, "1"), (None, None)])
def test_without_an_id_the_date_amount_and_payee_decide(before, after):
    imported = []
    sync(imported, seen(2, payee="Cafe", bank_id=before))

    changes = sync(imported, seen(2, payee="Bakery", bank_id=after), seen(2, payee="Cafe", bank_id=after and "2"))

    assert [t.payee for t in changes.new] == ["Bakery"] and not changes.withdrawn
    assert imported[0].bank_id == (after and "2")


def test_a_repeated_bank_id_does_not_hide_a_transaction():
    imported = []
    sync(imported, seen(2, payee="Cafe", bank_id="1"))

    changes = sync(
        imported,
        seen(2, payee="Bakery", bank_id="1"),
        seen(2, payee="Cafe", bank_id="1"),
        seen(3, payee="Cafe", bank_id="1"),
    )

    assert [(t.payee, t.date.day) for t in changes.new] == [("Bakery", 2), ("Cafe", 3)]
    assert not changes.withdrawn


def test_removed_transactions_keep_their_import_id():
    imported = []
    sync(imported, seen(2))
    imported[0].removed = True

    [new] = sync(imported, seen(2)).new

    assert new.import_id == "YNAB:-2500:2026-01-02:2"


@pytest.mark.parametrize("asked", [{"since": 1}, {"since": 5}, {"account": "reconnected"}])
@pytest.mark.parametrize("again", [seen(6, bank_id="1"), seen(5, -9, bank_id="1")])
def test_the_same_id_with_another_date_or_amount_has_changed(again, asked):
    imported = []
    sync(imported, seen(5, bank_id="1"))

    assert sync(imported, again, **asked) == Changes(changed=[(imported[0], again)])


def test_an_id_used_again_does_not_change_an_older_transaction():
    imported = []
    sync(imported, seen(5, bank_id="1"))

    changes = sync(imported, seen(9, bank_id="1"), since=6)

    assert len(changes.new) == 1 and not changes.changed and not changes.withdrawn


@pytest.mark.parametrize("asked", [{"since": 5}, {"since": 6}, {"account": "other"}])
def test_transactions_that_were_not_asked_for_are_not_withdrawn(asked):
    imported = []
    sync(imported, seen(5))

    assert not sync(imported, seen(9, -1), **asked).withdrawn
