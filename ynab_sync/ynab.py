"""The parts of the YNAB API this tool uses, on top of the generated client."""

from dataclasses import dataclass
from types import ModuleType
from typing import Any, Self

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


class YNABClient:
    def __init__(self, api_key: str):
        self._client = AuthenticatedClient(base_url=BASE_URL, token=api_key, timeout=TIMEOUT)

    def __enter__(self) -> Self:
        return self

    def __exit__(self, *exc: object) -> None:
        self._client.get_httpx_client().close()

    def get_currency(self, plan_id: str) -> str | None:
        """The plan's ISO currency code, or None if YNAB does not have one."""
        settings = self._call(get_plan_settings_by_id, plan_id).data.settings
        return settings.currency_format.iso_code if settings.currency_format else None

    def create_transactions(self, plan_id: str, transactions: list[NewTransaction]) -> ImportResult:
        """Create transactions, skipping any whose import_id the account already has."""
        body = PostTransactionsWrapper(transactions=transactions)
        data = self._call(create_transaction, plan_id, body=body).data
        return ImportResult(
            added=len(data.transaction_ids),
            duplicates=len(data.duplicate_import_ids or []),
        )

    def _call(self, endpoint: ModuleType, *args: Any, **kwargs: Any) -> Any:
        return call("YNAB", endpoint, *args, client=self._client, **kwargs)
