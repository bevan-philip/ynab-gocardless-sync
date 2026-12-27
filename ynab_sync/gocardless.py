"""The parts of the GoCardless Bank Account Data API this tool uses, on top of the generated client."""

from datetime import date
from types import ModuleType
from typing import Any, Self

from .gocardless_api import AuthenticatedClient, Client
from .gocardless_api.api.accounts import (
    retrieve_account_balances,
    retrieve_account_details,
    retrieve_account_metadata,
    retrieve_account_transactions,
)
from .gocardless_api.api.institutions import retrieve_all_supported_institutions_in_a_given_country
from .gocardless_api.api.requisitions import create_requisition, requisition_by_id
from .gocardless_api.api.token import obtain_new_accessrefresh_token_pair
from .gocardless_api.models import (
    Account,
    BalanceSchema,
    DetailSchema,
    Integration,
    JWTObtainPairRequest,
    Requisition,
    RequisitionRequest,
    SpectacularRequisition,
    TransactionSchema,
)
from .http import TIMEOUT, call

BASE_URL = "https://bankaccountdata.gocardless.com"


class GoCardlessClient:
    """Fetches an access token on first use, so callers need not think about it."""

    def __init__(self, secret_id: str, secret_key: str):
        self._credentials = JWTObtainPairRequest(secret_id=secret_id, secret_key=secret_key)
        self._client: AuthenticatedClient | None = None

    def __enter__(self) -> Self:
        return self

    def __exit__(self, *exc: object) -> None:
        if self._client:
            self._client.get_httpx_client().close()

    def get_institutions(self, country_code: str = "gb") -> list[Integration]:
        """List the banks available in a country."""
        return self._call(retrieve_all_supported_institutions_in_a_given_country, country=country_code)

    def create_requisition(self, redirect_url: str, institution_id: str) -> SpectacularRequisition:
        """Start linking a bank. The user completes it by visiting the returned link."""
        body = RequisitionRequest(redirect=redirect_url, institution_id=institution_id)
        return self._call(create_requisition, body=body)

    def get_requisition(self, requisition_id: str) -> Requisition:
        """Get the state of a bank link and the accounts it covers."""
        return self._call(requisition_by_id, requisition_id)

    def get_account(self, account_id: str) -> Account:
        """Get an account's GoCardless record, such as its IBAN and status."""
        return self._call(retrieve_account_metadata, account_id)

    def get_account_details(self, account_id: str) -> DetailSchema:
        """Get what the bank says about an account, such as its name and currency."""
        return self._call(retrieve_account_details, account_id).account

    def get_account_balances(self, account_id: str) -> list[BalanceSchema]:
        """Get an account's balances."""
        return self._call(retrieve_account_balances, account_id).balances or []

    def get_booked_transactions(self, account_id: str, date_from: date) -> list[TransactionSchema]:
        """Get an account's booked transactions from a date onwards."""
        return self._call(retrieve_account_transactions, account_id, date_from=date_from).transactions.booked

    def _call(self, endpoint: ModuleType, *args: Any, **kwargs: Any) -> Any:
        if self._client is None:
            with Client(base_url=BASE_URL, timeout=TIMEOUT) as anonymous:
                token = call(
                    "GoCardless", obtain_new_accessrefresh_token_pair, client=anonymous, body=self._credentials
                )
            self._client = AuthenticatedClient(base_url=BASE_URL, token=token.access, timeout=TIMEOUT)
        return call("GoCardless", endpoint, *args, client=self._client, **kwargs)
