"""The parts of the YNAB API this tool uses, on top of the generated client."""

from dataclasses import dataclass
from datetime import date
from typing import Self

from .http import TIMEOUT, call
from .ynab_api import AuthenticatedClient
from .ynab_api.api.plans import get_plan_settings_by_id
from .ynab_api.api.transactions import (
    create_transaction,
    delete_transaction,
    get_transactions_by_account,
    update_transactions,
)
from .ynab_api.models import (
    NewTransaction,
    PatchTransactionsWrapper,
    PostTransactionsWrapper,
    SaveTransactionWithIdOrImportId,
    TransactionClearedStatus,
    TransactionDetail,
)
from .ynab_api.types import UNSET

BASE_URL = "https://api.ynab.com/v1"


@dataclass(frozen=True)
class ImportResult:
    added: int
    duplicates: int


@dataclass(frozen=True)
class ExistingTransaction:
    id: str
    approved: bool
    split: bool  # YNAB ignores a new date or amount for these
    locked: bool  # Reconciled or a transfer: changing it would upset something else in YNAB


@dataclass(frozen=True)
class TransactionUpdate:
    transaction: ExistingTransaction
    date: date | None  # None leaves it as it is
    amount: int | None


def _is_transfer(txn: TransactionDetail) -> bool:
    # Also if only a part of it is one, which the transaction itself does not say
    return any(part.transfer_account_id and not part.deleted for part in (txn, *txn.subtransactions))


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
        data = call(
            "YNAB",
            get_transactions_by_account.sync_detailed,
            plan_id,
            account_id,
            since_date=since,
            client=self._client,
        ).data
        return {
            txn.import_id: ExistingTransaction(
                id=txn.id,
                approved=txn.approved,
                split=any(not part.deleted for part in txn.subtransactions),
                locked=txn.cleared == TransactionClearedStatus.RECONCILED or _is_transfer(txn),
            )
            for txn in data.transactions
            if txn.import_id and not txn.deleted
        }

    def update_transactions(self, plan_id: str, updates: list[TransactionUpdate]) -> None:
        """Change the date or amount of transactions, and nothing else about them."""
        body = PatchTransactionsWrapper(
            transactions=[
                SaveTransactionWithIdOrImportId(
                    id=update.transaction.id,
                    date=update.date or UNSET,
                    amount=UNSET if update.amount is None else update.amount,
                    # The schema can be read as saying that leaving this out clears it
                    approved=update.transaction.approved,
                )
                for update in updates
            ]
        )
        call("YNAB", update_transactions.sync_detailed, plan_id, body=body, client=self._client)

    def delete_transaction(self, plan_id: str, transaction_id: str) -> None:
        """Delete a transaction, given by YNAB id."""
        call("YNAB", delete_transaction.sync_detailed, plan_id, transaction_id, client=self._client)
