from datetime import date, timedelta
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


def test_amounts_are_exact():
    pence = range(1, 100_001)
    transactions = convert(*(booked("2026-01-02", f"-{p // 100}.{p % 100:02}") for p in pence))

    assert [t.amount for t in transactions] == [-p * 10 for p in pence]


def test_payee_is_the_other_party():
    parties = {"debtorName": "Payer", "creditorName": "Payee"}
    no_text = {"remittanceInformationUnstructured": None}

    def payee(amount, **fields):
        return convert(booked("2026-01-02", amount, **fields))[0].payee_name

    assert payee("-1.00", **parties) == "Payee"
    assert payee("1.00", **parties) == "Payer"
    assert payee("-1.00", debtorName="Account holder") == "Shop"
    assert payee("-1.00", **no_text, remittanceInformationUnstructuredArray=["Card", "Cafe"]) == "Card Cafe"
    assert payee("-1.00", **no_text) == "Unknown"
    assert len(payee("-1.00", creditorName="x" * 400)) == 200


def test_date_falls_back_and_undated_transactions_are_skipped():
    transactions = convert(
        booked(None, "-1.00", bookingDateTime="2026-01-03T23:30:00Z"),
        booked(None, "-2.00", valueDate="2026-01-04"),
        booked(None, "-3.00"),
    )

    assert [(t.date.day, t.amount) for t in transactions] == [(3, -1000), (4, -2000)]


def test_future_transactions_are_left_for_a_later_sync():
    tomorrow = (date.today() + timedelta(days=1)).isoformat()

    assert convert(booked(tomorrow, "-1.00")) == []


def test_import_ids_tell_identical_transactions_apart():
    transactions = convert(
        booked("2026-01-02", "-2.50"), booked("2026-01-02", "-2.50"), booked("2026-01-03", "-2.50")
    )

    assert [t.import_id for t in transactions] == [
        "YNAB:-2500:2026-01-02:1",
        "YNAB:-2500:2026-01-02:2",
        "YNAB:-2500:2026-01-03:1",
    ]
