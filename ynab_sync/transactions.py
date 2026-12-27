"""Conversion of bank transactions into YNAB transactions."""

from typing import List, Dict, Any

from .gocardless_api.models import TransactionSchema

def prepare_ynab_transactions(
    booked: List[TransactionSchema],
    account_id: str
) -> List[Dict[str, Any]]:
    """Convert bank transactions to YNAB format."""
    ynab_transactions = []
    
    # Process booked transactions
    for txn in booked:
        # Convert amount from string to float and handle negative amounts
        ynab_transactions.append({
            "account_id": account_id,
            "date": txn.booking_date,  # Already in YYYY-MM-DD format
            "amount": int(float(txn.transaction_amount.amount) * 1000),  # Convert to milliunits
            "payee_name": txn.debtor_name or txn.remittance_information_unstructured or "Unknown",
        })
    
    return ynab_transactions
