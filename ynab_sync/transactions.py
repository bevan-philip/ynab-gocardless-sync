"""Conversion of bank transactions into YNAB transactions."""

from datetime import date
from uuid import UUID

from .gocardless_api.models import TransactionSchema
from .ynab_api.models import NewTransaction


def prepare_ynab_transactions(booked: list[TransactionSchema], account_id: UUID) -> list[NewTransaction]:
    """Convert an account's booked transactions to YNAB format."""
    return [
        NewTransaction(
            account_id=account_id,
            date=date.fromisoformat(txn.booking_date),
            amount=int(float(txn.transaction_amount.amount) * 1000),  # Convert to milliunits
            payee_name=txn.debtor_name or txn.remittance_information_unstructured or "Unknown",
        )
        for txn in booked
    ]
