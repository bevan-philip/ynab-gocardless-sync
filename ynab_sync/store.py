"""Remembers which transactions were imported, between syncs."""

from .ledger import ImportedTransaction


class TransactionStore:
    """Keyed by YNAB account, because bank account ids can change on reconnecting."""

    def load(self, ynab_account_id: str) -> list[ImportedTransaction]:  # noqa: ARG002 -- stub
        """Get everything imported into an account, oldest import first."""
        return []

    def save(self, ynab_account_id: str, transactions: list[ImportedTransaction]) -> None:
        """Add or update an account's transactions, all or none of them."""
