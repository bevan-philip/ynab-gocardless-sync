from datetime import date, time, timedelta
from decimal import Decimal

import pytest
from hypothesis import given
from hypothesis import strategies as st

from tests.conftest import POST_TRANSACTIONS, YNAB_A, booked
from ynab_sync.errors import SyncError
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


# The schema allows any text for these
@pytest.mark.parametrize("amount", ["", "abc", "1,50", "NaN", "sNaN", "-Infinity", "1e400", "1e999999999", str(2**63)])
def test_unreadable_amounts_are_reported(amount):
    with pytest.raises(SyncError, match="amount that could not be read"):
        convert(booked("2026-01-02", amount))


@pytest.mark.parametrize("day", ["soon", "02/01/2026", "2026-02-30", "2026-1-2", "0000-01-01"])
def test_unreadable_dates_are_reported(day):
    with pytest.raises(SyncError, match="date that could not be read"):
        convert(booked(day, "-1.00"))


@given(st.text() | st.dates().map(str), st.text() | st.decimals().map(str))
def test_any_text_is_either_read_or_reported(day, amount):
    try:
        result = convert(booked(day, amount))
    except SyncError:
        return
    assert all(abs(Decimal(amount) * 1000 - txn.amount) < 1 for txn in result)


def optional(strategy):
    return st.none() | strategy


TODAY = date.today()  # Later ones would be left out
DATES = st.dates(max_value=TODAY).map(date.isoformat)
DATE_TIMES = st.builds("{}T{}Z".format, DATES, st.times().map(time.isoformat))
HALVES = st.characters(categories=["Cs"])  # Of characters, which JSON allows
TEXT = st.text() | st.text(HALVES, min_size=1)
NAMES = TEXT | st.text(min_size=195, max_size=205)  # Around what YNAB takes
BOOKED = st.builds(
    booked,
    optional(DATES),
    st.integers(-(10**12), 10**12).map(lambda amount: f"{Decimal(amount) / 1000:f}"),
    bookingDateTime=optional(DATE_TIMES),
    valueDate=optional(DATES),
    valueDateTime=optional(DATE_TIMES),
    creditorName=optional(NAMES),
    debtorName=optional(NAMES),
    remittanceInformationUnstructured=optional(NAMES),
    remittanceInformationUnstructuredArray=optional(st.lists(TEXT)),
    transactionId=optional(TEXT),
)


@given(BOOKED)
def test_whatever_the_bank_sends_becomes_what_ynab_accepts(sent):
    dated = any(sent[key] for key in ("bookingDate", "bookingDateTime", "valueDate", "valueDateTime"))

    result = convert(sent)

    assert len(result) == dated
    for txn in result:
        assert Decimal(txn.amount) == Decimal(sent["transactionAmount"]["amount"]) * 1000
        assert txn.bank_id != ""
        new = {"account_id": YNAB_A, "date": txn.date.isoformat(), "amount": txn.amount, "payee_name": txn.payee}
        POST_TRANSACTIONS.validate({"transactions": [new]})
        assert txn.payee
        assert f"{txn.payee}{txn.bank_id}".encode()


@given(st.lists(BOOKED, max_size=5))
def test_transactions_are_converted_one_by_one(sent):
    def fields(transactions):
        return [(t.date, t.amount, t.payee, t.bank_id) for t in transactions]

    assert fields(convert(*sent)) == [field for txn in sent for field in fields(convert(txn))]
