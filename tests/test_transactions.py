from datetime import date
from uuid import UUID

from tests.conftest import YNAB_A, booked
from ynab_sync.gocardless_api.models import TransactionSchema
from ynab_sync.transactions import prepare_ynab_transactions

ACCOUNT = UUID(YNAB_A)


def convert(*transactions):
    return prepare_ynab_transactions([TransactionSchema.from_dict(t) for t in transactions], ACCOUNT)


def test_converts_a_transaction():
    [txn] = convert(booked("2026-01-02", "-50.25"))

    assert txn.account_id == ACCOUNT
    assert txn.date == date(2026, 1, 2)
    assert txn.amount == -50250
    assert txn.payee_name == "Shop"
