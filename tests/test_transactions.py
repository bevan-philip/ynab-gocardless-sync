from datetime import date, timedelta

from tests.conftest import booked
from ynab_sync.gocardless_api.models import TransactionSchema
from ynab_sync.transactions import read_bank_transactions


def convert(*transactions):
    return read_bank_transactions([TransactionSchema.from_dict(t) for t in transactions])


def test_converts_a_transaction():
    [txn] = convert(booked("2026-01-02", "-50.25"))

    assert txn.date == date(2026, 1, 2)
    assert txn.amount == -50250
    assert txn.payee == "Shop"


def test_uses_only_the_banks_own_id():
    [with_id, without] = convert(
        booked("2026-01-02", "-1.00", transactionId="bank", internalTransactionId="gocardless"),
        booked("2026-01-02", "-1.00", internalTransactionId="gocardless"),
    )

    assert (with_id.bank_id, without.bank_id) == ("bank", None)


def test_amounts_are_exact():
    pence = range(1, 100_001)
    transactions = convert(*(booked("2026-01-02", f"-{p // 100}.{p % 100:02}") for p in pence))

    assert [t.amount for t in transactions] == [-p * 10 for p in pence]


def test_payee_is_the_other_party():
    parties = {"debtorName": "Payer", "creditorName": "Payee"}
    no_text = {"remittanceInformationUnstructured": None}

    def payee(amount, **fields):
        return convert(booked("2026-01-02", amount, **fields))[0].payee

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
