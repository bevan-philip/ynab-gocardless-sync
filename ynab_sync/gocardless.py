"""The parts of the GoCardless Bank Account Data API this tool uses, on top of the generated client."""

from datetime import date
from typing import Self

from .errors import SyncError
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

    def __init__(self, secret_id: str, secret_key: str) -> None:
        self._credentials = JWTObtainPairRequest(secret_id=secret_id, secret_key=secret_key)
        self._client: AuthenticatedClient | None = None

    def __enter__(self) -> Self:
        return self

    def __exit__(self, *exc: object) -> None:
        if self._client:
            self._client.get_httpx_client().close()

    def get_institutions(self, country_code: str = "gb") -> list[Integration]:
        """List the banks available in a country."""
        return call(
            "GoCardless",
            retrieve_all_supported_institutions_in_a_given_country.sync_detailed,
            country=country_code,
            client=self._authenticated(),
        )

    def create_requisition(self, redirect_url: str, institution_id: str) -> SpectacularRequisition:
        """Start linking a bank. The user completes it by visiting the returned link."""
        body = RequisitionRequest(redirect=redirect_url, institution_id=institution_id)
        return call("GoCardless", create_requisition.sync_detailed, body=body, client=self._authenticated())

    def get_requisition(self, requisition_id: str) -> Requisition:
        """Get the state of a bank link and the accounts it covers."""
        return call(
            "GoCardless",
            requisition_by_id.sync_detailed,
            requisition_id,  # ty: ignore[invalid-argument-type] -- it only goes into the URL; GoCardless rejects bad ones
            client=self._authenticated(),
        )

    def get_account(self, account_id: str) -> Account:
        """Get an account's GoCardless record, such as its IBAN and status."""
        return call("GoCardless", retrieve_account_metadata.sync_detailed, account_id, client=self._authenticated())

    def get_account_details(self, account_id: str) -> DetailSchema:
        """Get what the bank says about an account, such as its name and currency."""
        response = call("GoCardless", retrieve_account_details.sync_detailed, account_id, client=self._authenticated())
        return response.account

    def get_account_balances(self, account_id: str) -> list[BalanceSchema]:
        """Get an account's balances."""
        response = call("GoCardless", retrieve_account_balances.sync_detailed, account_id, client=self._authenticated())
        return response.balances or []

    def get_booked_transactions(self, account_id: str, date_from: date) -> list[TransactionSchema]:
        """Get an account's booked transactions from a date onwards."""
        response = call(
            "GoCardless",
            retrieve_account_transactions.sync_detailed,
            account_id,
            date_from=date_from,
            client=self._authenticated(),
        )
        return response.transactions.booked

    def _authenticated(self) -> AuthenticatedClient:
        if self._client is None:
            with Client(base_url=BASE_URL, timeout=TIMEOUT) as anonymous:
                token = call(
                    "GoCardless",
                    obtain_new_accessrefresh_token_pair.sync_detailed,
                    client=anonymous,
                    body=self._credentials,
                )
            if not token.access:
                raise SyncError("GoCardless did not return an access token")
            self._client = AuthenticatedClient(base_url=BASE_URL, token=token.access, timeout=TIMEOUT)
        return self._client
