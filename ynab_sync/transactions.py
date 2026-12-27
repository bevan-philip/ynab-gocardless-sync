"""Conversion of bank transactions into YNAB transactions."""

from typing import List, Dict, Any

def prepare_ynab_transactions(
    bank_transactions: Dict[str, List[Dict[str, Any]]],
    account_id: str
) -> List[Dict[str, Any]]:
    """Convert bank transactions to YNAB format."""
    ynab_transactions = []
    
    # Process booked transactions
    for txn in bank_transactions.get("transactions", {}).get("booked", []):
        # Convert amount from string to float and handle negative amounts
        ynab_transactions.append({
            "account_id": account_id,
            "date": txn["bookingDate"],  # Already in YYYY-MM-DD format
            "amount": int(float(txn["transactionAmount"]["amount"]) * 1000),  # Convert to milliunits
            "payee_name": txn.get("debtorName", txn.get("remittanceInformationUnstructured", "Unknown")),
        })
    
    return ynab_transactions
