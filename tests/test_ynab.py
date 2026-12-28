from datetime import date
from uuid import UUID

import pytest

from tests.conftest import YNAB_A, YNAB_B
from ynab_sync.ynab import TransactionUpdate, YNABClient
from ynab_sync.ynab_api.models import NewTransaction

JANUARY = date(2026, 1, 1)
PART = {"id": "part", "transaction_id": "t0", "amount": -500, "deleted": False}


@pytest.fixture
def client(ynab):
    with YNABClient("ynab-key") as client:
        client.create_transactions(
            "plan-1",
            [
                NewTransaction(account_id=UUID(YNAB_A), date=date(2026, 1, 2), amount=-1000, import_id="one"),
                NewTransaction(account_id=UUID(YNAB_A), date=date(2026, 1, 3), amount=-2000),
            ],
        )
        yield client


def test_lists_imported_transactions(client):
    assert list(client.get_transactions("plan-1", YNAB_A, JANUARY)) == ["one"]
    assert client.get_transactions("plan-1", YNAB_A, date(2026, 1, 3)) == {}


@pytest.mark.parametrize(
    ("fields", "locked"),
    [
        ({}, False),
        ({"cleared": "reconciled"}, True),
        ({"transfer_account_id": YNAB_B}, True),
        ({"subtransactions": [PART]}, False),
        ({"subtransactions": [PART, {**PART, "transfer_account_id": YNAB_B}]}, True),
    ],
)
def test_locks_what_should_not_be_changed(client, ynab, fields, locked):
    ynab.rows[0] |= {"cleared": "cleared", **fields}

    assert client.get_transactions("plan-1", YNAB_A, JANUARY)["one"].locked == locked


@pytest.mark.parametrize(
    ("to_date", "to_amount", "changes"),
    [(date(2026, 1, 9), None, {"date": "2026-01-09"}), (None, -1500, {"amount": -1500}), (None, 0, {"amount": 0})],
)
def test_updates_nothing_but_what_is_given(client, ynab, to_date, to_amount, changes):
    ynab.rows[0] |= {"approved": True, "memo": "Lunch"}
    before = dict(ynab.rows[0])
    [transaction] = client.get_transactions("plan-1", YNAB_A, JANUARY).values()

    client.update_transactions("plan-1", [TransactionUpdate(transaction, to_date, to_amount)])

    assert ynab.rows[0] == {**before, **changes}


def test_recognises_splits(client, ynab):
    ynab.rows[0]["subtransactions"] = [{**PART, "deleted": True}]
    assert not client.get_transactions("plan-1", YNAB_A, JANUARY)["one"].split

    ynab.rows[0]["subtransactions"] = [PART]
    assert client.get_transactions("plan-1", YNAB_A, JANUARY)["one"].split


def test_deletes(client, ynab):
    client.delete_transaction("plan-1", client.get_transactions("plan-1", YNAB_A, JANUARY)["one"].id)

    assert ynab.amounts() == {-2000: 1}
