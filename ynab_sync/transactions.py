"""Conversion of bank transactions into YNAB transactions."""

import logging
from collections import Counter
from datetime import date
from decimal import Decimal
from uuid import UUID

from .errors import SyncError
from .gocardless_api.models import TransactionSchema
from .ynab_api.models import NewTransaction, TransactionClearedStatus

logger = logging.getLogger(__name__)

MAX_PAYEE_LENGTH = 200  # From YNAB's schema; the generated client does not enforce it


def prepare_ynab_transactions(
    booked: list[TransactionSchema], account_id: UUID, currency: str | None = None
) -> list[NewTransaction]:
    """Convert an account's booked transactions to YNAB format.

    Each gets an import_id of the form YNAB:[milliunits]:[date]:[occurrence].
    YNAB ignores an import_id the account already has, which makes it safe to
    send a transaction again. This is the format YNAB's own file and direct
    imports use, so those do not duplicate ours either. Transaction ids
    would be more specific, but some banks change or repeat theirs, and
    GoCardless's own can change when the user reconnects.

    The occurrence is only stable if each day's transactions are always
    converted together, so never split an account's day over several calls.

    Raises SyncError if a transaction is not in the given currency, because a
    YNAB plan has only one and would take the number at face value.
    """
    today = date.today()
    occurrences = Counter()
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
        occurrences[booked_on, amount] += 1
        result.append(
            NewTransaction(
                account_id=account_id,
                date=booked_on,
                amount=amount,
                payee_name=_payee(txn, outgoing=amount < 0),
                import_id=f"YNAB:{amount}:{booked_on}:{occurrences[booked_on, amount]}",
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


def _payee(txn: TransactionSchema, *, outgoing: bool) -> str:
    # The other party. The remaining name, if there is one, is the account holder.
    payee = (
        (txn.creditor_name if outgoing else txn.debtor_name)
        or txn.remittance_information_unstructured
        or " ".join(txn.remittance_information_unstructured_array or [])
        or "Unknown"
    )
    return payee[:MAX_PAYEE_LENGTH]
