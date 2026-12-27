"""The parts of the YNAB API this tool uses, on top of the generated client."""

from dataclasses import dataclass
from datetime import date
from typing import Self

from .http import TIMEOUT, call
from .ynab_api import AuthenticatedClient
from .ynab_api.api.plans import get_plan_settings_by_id
from .ynab_api.api.transactions import create_transaction
from .ynab_api.models import NewTransaction, PostTransactionsWrapper

BASE_URL = "https://api.ynab.com/v1"


@dataclass(frozen=True)
class ImportResult:
    added: int
    duplicates: int


@dataclass(frozen=True)
class ExistingTransaction:
    id: str
    locked: bool  # Changing it would upset something else in YNAB


class YNABClient:
    def __init__(self, api_key: str) -> None:
        self._client = AuthenticatedClient(base_url=BASE_URL, token=api_key, timeout=TIMEOUT)

    def __enter__(self) -> Self:
        return self

    def __exit__(self, *exc: object) -> None:
        self._client.get_httpx_client().close()

    def get_currency(self, plan_id: str) -> str | None:
        """The plan's ISO currency code, or None if YNAB does not have one."""
        settings = call("YNAB", get_plan_settings_by_id.sync_detailed, plan_id, client=self._client).data.settings
        return settings.currency_format.iso_code if settings.currency_format else None

    def create_transactions(self, plan_id: str, transactions: list[NewTransaction]) -> ImportResult:
        """Create transactions, skipping any whose import_id the account already has."""
        body = PostTransactionsWrapper(transactions=transactions)
        data = call("YNAB", create_transaction.sync_detailed, plan_id, body=body, client=self._client).data
        return ImportResult(
            added=len(data.transaction_ids),
            duplicates=len(data.duplicate_import_ids or []),
        )

    def get_transactions(self, plan_id: str, account_id: str, since: date) -> dict[str, ExistingTransaction]:
        """Get an account's imported transactions by import_id."""
        raise NotImplementedError

    def delete_transaction(self, plan_id: str, transaction_id: str) -> None:
        """Delete a transaction, given by YNAB id."""
        raise NotImplementedError
