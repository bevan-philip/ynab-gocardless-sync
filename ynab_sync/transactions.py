"""Reads what the bank says about a transaction."""

import logging
from dataclasses import dataclass
from datetime import date
from decimal import Decimal

from .errors import SyncError
from .gocardless_api.models import TransactionSchema

logger = logging.getLogger(__name__)

MAX_PAYEE_LENGTH = 200  # From YNAB's schema; the generated client does not enforce it
MAX_MILLIUNITS = 2**63 - 1  # Likewise


@dataclass(frozen=True, eq=False)  # Two that look the same are still two
class BankTransaction:
    date: date
    amount: int  # Milliunits; negative for money going out
    payee: str
    # Some banks omit or repeat it. GoCardless's own internalTransactionId is no
    # substitute, because it can change for all of a bank's accounts at once.
    bank_id: str | None


def read_bank_transactions(booked: list[TransactionSchema], currency: str | None = None) -> list[BankTransaction]:
    """Convert an account's booked transactions, leaving out those YNAB cannot take yet.

    Raises SyncError if a transaction is not in the given currency, because a
    YNAB plan has only one and would take the number at face value. Also if its
    date or amount makes no sense: left out, it would seem to be withdrawn.
    """
    today = date.today()
    result = []
    for txn in booked:
        booked_on = _date(txn)
        if booked_on is None:
            logger.warning("Skipped a transaction that has no date")
            continue
        if booked_on > today:
            continue  # YNAB rejects the whole batch. A later sync will pick it up.
        if currency and txn.transaction_amount.currency != currency:
            raise SyncError(f"has {txn.transaction_amount.currency} transactions, but the YNAB plan is in {currency}")
        amount = _milliunits(txn)
        result.append(
            BankTransaction(
                date=booked_on,
                amount=amount,
                payee=_payee(txn, outgoing=amount < 0),
                bank_id=_encodable(txn.transaction_id or "") or None,
            )
        )
    return result


def _date(txn: TransactionSchema) -> date | None:
    # Banks may leave out any of these
    value = txn.booking_date or txn.booking_date_time or txn.value_date or txn.value_date_time
    try:
        return date.fromisoformat(value[:10]) if value else None
    except ValueError:
        raise SyncError("has a transaction with a date that could not be read") from None


def _milliunits(txn: TransactionSchema) -> int:
    # Not via float: int(float("2.01") * 1000) is 2009
    try:
        amount = Decimal(txn.transaction_amount.amount) * 1000
        if abs(amount) <= MAX_MILLIUNITS:
            return int(amount)
    except ArithmeticError:  # Not a number, in one way or another
        pass
    raise SyncError("has a transaction with an amount that could not be read")


def _payee(txn: TransactionSchema, *, outgoing: bool) -> str:
    # The other party. The remaining name, if there is one, is the account holder.
    payee = (
        (txn.creditor_name if outgoing else txn.debtor_name)
        or txn.remittance_information_unstructured
        or " ".join(txn.remittance_information_unstructured_array or [])
        or "Unknown"
    )
    return _encodable(payee)[:MAX_PAYEE_LENGTH]


def _encodable(text: str) -> str:
    # JSON can hold half an emoji, if a bank cuts a text short. Neither YNAB nor the database can.
    return text.encode(errors="replace").decode()
