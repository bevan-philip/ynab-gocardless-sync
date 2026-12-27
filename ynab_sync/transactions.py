"""Conversion of bank transactions into YNAB transactions."""

import logging
from datetime import date
from decimal import Decimal
from uuid import UUID

from .gocardless_api.models import TransactionSchema
from .ynab_api.models import NewTransaction, TransactionClearedStatus

logger = logging.getLogger(__name__)

MAX_PAYEE_LENGTH = 200  # From YNAB's schema; the generated client does not enforce it


def prepare_ynab_transactions(booked: list[TransactionSchema], account_id: UUID) -> list[NewTransaction]:
    """Convert an account's booked transactions to YNAB format."""
    today = date.today()
    result = []
    for txn in booked:
        booked_on = _date(txn)
        if booked_on is None:
            logger.warning("Skipped a transaction that has no date")
            continue
        if booked_on > today:
            continue  # YNAB rejects the whole batch. A later sync will pick it up.
        amount = _milliunits(txn)
        result.append(
            NewTransaction(
                account_id=account_id,
                date=booked_on,
                amount=amount,
                payee_name=_payee(txn, outgoing=amount < 0),
                cleared=TransactionClearedStatus.CLEARED,
            )
        )
    return result


def _date(txn: TransactionSchema) -> date | None:
    # Banks may leave out any of these
    value = txn.booking_date or txn.booking_date_time or txn.value_date or txn.value_date_time
    return date.fromisoformat(value[:10]) if value else None


def _milliunits(txn: TransactionSchema) -> int:
    # Not via float: int(float("2.01") * 1000) is 2009
    return int(Decimal(txn.transaction_amount.amount) * 1000)


def _payee(txn: TransactionSchema, outgoing: bool) -> str:
    # The other party. The remaining name, if there is one, is the account holder.
    payee = (
        (txn.creditor_name if outgoing else txn.debtor_name)
        or txn.remittance_information_unstructured
        or " ".join(txn.remittance_information_unstructured_array or [])
        or "Unknown"
    )
    return payee[:MAX_PAYEE_LENGTH]
