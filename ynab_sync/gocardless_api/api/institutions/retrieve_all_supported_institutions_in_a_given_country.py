from http import HTTPStatus
from typing import Any

import httpx2

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.integration import Integration
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    access_scopes_supported: str | Unset = UNSET,
    account_selection_supported: str | Unset = UNSET,
    business_accounts_supported: str | Unset = UNSET,
    card_accounts_supported: str | Unset = UNSET,
    corporate_accounts_supported: str | Unset = UNSET,
    country: str | Unset = UNSET,
    pending_transactions_supported: str | Unset = UNSET,
    private_accounts_supported: str | Unset = UNSET,
    read_debtor_account_supported: str | Unset = UNSET,
    read_refund_account_supported: str | Unset = UNSET,
    separate_continuous_history_consent_supported: str | Unset = UNSET,
    ssn_verification_supported: str | Unset = UNSET,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    params["access_scopes_supported"] = access_scopes_supported

    params["account_selection_supported"] = account_selection_supported

    params["business_accounts_supported"] = business_accounts_supported

    params["card_accounts_supported"] = card_accounts_supported

    params["corporate_accounts_supported"] = corporate_accounts_supported

    params["country"] = country

    params["pending_transactions_supported"] = pending_transactions_supported

    params["private_accounts_supported"] = private_accounts_supported

    params["read_debtor_account_supported"] = read_debtor_account_supported

    params["read_refund_account_supported"] = read_refund_account_supported

    params["separate_continuous_history_consent_supported"] = (
        separate_continuous_history_consent_supported
    )

    params["ssn_verification_supported"] = ssn_verification_supported

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/api/v2/institutions/",
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx2.Response
) -> list[Integration] | None:
    if response.status_code == 200:
        response_200 = []
        _response_200 = response.json()
        for response_200_item_data in _response_200:
            response_200_item = Integration.from_dict(response_200_item_data)

            response_200.append(response_200_item)

        return response_200

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx2.Response
) -> Response[list[Integration]]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    access_scopes_supported: str | Unset = UNSET,
    account_selection_supported: str | Unset = UNSET,
    business_accounts_supported: str | Unset = UNSET,
    card_accounts_supported: str | Unset = UNSET,
    corporate_accounts_supported: str | Unset = UNSET,
    country: str | Unset = UNSET,
    pending_transactions_supported: str | Unset = UNSET,
    private_accounts_supported: str | Unset = UNSET,
    read_debtor_account_supported: str | Unset = UNSET,
    read_refund_account_supported: str | Unset = UNSET,
    separate_continuous_history_consent_supported: str | Unset = UNSET,
    ssn_verification_supported: str | Unset = UNSET,
) -> Response[list[Integration]]:
    """List all available institutions

    Args:
        access_scopes_supported (str | Unset):
        account_selection_supported (str | Unset):
        business_accounts_supported (str | Unset):
        card_accounts_supported (str | Unset):
        corporate_accounts_supported (str | Unset):
        country (str | Unset):
        pending_transactions_supported (str | Unset):
        private_accounts_supported (str | Unset):
        read_debtor_account_supported (str | Unset):
        read_refund_account_supported (str | Unset):
        separate_continuous_history_consent_supported (str | Unset):
        ssn_verification_supported (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[list[Integration]]
    """

    kwargs = _get_kwargs(
        access_scopes_supported=access_scopes_supported,
        account_selection_supported=account_selection_supported,
        business_accounts_supported=business_accounts_supported,
        card_accounts_supported=card_accounts_supported,
        corporate_accounts_supported=corporate_accounts_supported,
        country=country,
        pending_transactions_supported=pending_transactions_supported,
        private_accounts_supported=private_accounts_supported,
        read_debtor_account_supported=read_debtor_account_supported,
        read_refund_account_supported=read_refund_account_supported,
        separate_continuous_history_consent_supported=separate_continuous_history_consent_supported,
        ssn_verification_supported=ssn_verification_supported,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    access_scopes_supported: str | Unset = UNSET,
    account_selection_supported: str | Unset = UNSET,
    business_accounts_supported: str | Unset = UNSET,
    card_accounts_supported: str | Unset = UNSET,
    corporate_accounts_supported: str | Unset = UNSET,
    country: str | Unset = UNSET,
    pending_transactions_supported: str | Unset = UNSET,
    private_accounts_supported: str | Unset = UNSET,
    read_debtor_account_supported: str | Unset = UNSET,
    read_refund_account_supported: str | Unset = UNSET,
    separate_continuous_history_consent_supported: str | Unset = UNSET,
    ssn_verification_supported: str | Unset = UNSET,
) -> list[Integration] | None:
    """List all available institutions

    Args:
        access_scopes_supported (str | Unset):
        account_selection_supported (str | Unset):
        business_accounts_supported (str | Unset):
        card_accounts_supported (str | Unset):
        corporate_accounts_supported (str | Unset):
        country (str | Unset):
        pending_transactions_supported (str | Unset):
        private_accounts_supported (str | Unset):
        read_debtor_account_supported (str | Unset):
        read_refund_account_supported (str | Unset):
        separate_continuous_history_consent_supported (str | Unset):
        ssn_verification_supported (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        list[Integration]
    """

    return sync_detailed(
        client=client,
        access_scopes_supported=access_scopes_supported,
        account_selection_supported=account_selection_supported,
        business_accounts_supported=business_accounts_supported,
        card_accounts_supported=card_accounts_supported,
        corporate_accounts_supported=corporate_accounts_supported,
        country=country,
        pending_transactions_supported=pending_transactions_supported,
        private_accounts_supported=private_accounts_supported,
        read_debtor_account_supported=read_debtor_account_supported,
        read_refund_account_supported=read_refund_account_supported,
        separate_continuous_history_consent_supported=separate_continuous_history_consent_supported,
        ssn_verification_supported=ssn_verification_supported,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    access_scopes_supported: str | Unset = UNSET,
    account_selection_supported: str | Unset = UNSET,
    business_accounts_supported: str | Unset = UNSET,
    card_accounts_supported: str | Unset = UNSET,
    corporate_accounts_supported: str | Unset = UNSET,
    country: str | Unset = UNSET,
    pending_transactions_supported: str | Unset = UNSET,
    private_accounts_supported: str | Unset = UNSET,
    read_debtor_account_supported: str | Unset = UNSET,
    read_refund_account_supported: str | Unset = UNSET,
    separate_continuous_history_consent_supported: str | Unset = UNSET,
    ssn_verification_supported: str | Unset = UNSET,
) -> Response[list[Integration]]:
    """List all available institutions

    Args:
        access_scopes_supported (str | Unset):
        account_selection_supported (str | Unset):
        business_accounts_supported (str | Unset):
        card_accounts_supported (str | Unset):
        corporate_accounts_supported (str | Unset):
        country (str | Unset):
        pending_transactions_supported (str | Unset):
        private_accounts_supported (str | Unset):
        read_debtor_account_supported (str | Unset):
        read_refund_account_supported (str | Unset):
        separate_continuous_history_consent_supported (str | Unset):
        ssn_verification_supported (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[list[Integration]]
    """

    kwargs = _get_kwargs(
        access_scopes_supported=access_scopes_supported,
        account_selection_supported=account_selection_supported,
        business_accounts_supported=business_accounts_supported,
        card_accounts_supported=card_accounts_supported,
        corporate_accounts_supported=corporate_accounts_supported,
        country=country,
        pending_transactions_supported=pending_transactions_supported,
        private_accounts_supported=private_accounts_supported,
        read_debtor_account_supported=read_debtor_account_supported,
        read_refund_account_supported=read_refund_account_supported,
        separate_continuous_history_consent_supported=separate_continuous_history_consent_supported,
        ssn_verification_supported=ssn_verification_supported,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    access_scopes_supported: str | Unset = UNSET,
    account_selection_supported: str | Unset = UNSET,
    business_accounts_supported: str | Unset = UNSET,
    card_accounts_supported: str | Unset = UNSET,
    corporate_accounts_supported: str | Unset = UNSET,
    country: str | Unset = UNSET,
    pending_transactions_supported: str | Unset = UNSET,
    private_accounts_supported: str | Unset = UNSET,
    read_debtor_account_supported: str | Unset = UNSET,
    read_refund_account_supported: str | Unset = UNSET,
    separate_continuous_history_consent_supported: str | Unset = UNSET,
    ssn_verification_supported: str | Unset = UNSET,
) -> list[Integration] | None:
    """List all available institutions

    Args:
        access_scopes_supported (str | Unset):
        account_selection_supported (str | Unset):
        business_accounts_supported (str | Unset):
        card_accounts_supported (str | Unset):
        corporate_accounts_supported (str | Unset):
        country (str | Unset):
        pending_transactions_supported (str | Unset):
        private_accounts_supported (str | Unset):
        read_debtor_account_supported (str | Unset):
        read_refund_account_supported (str | Unset):
        separate_continuous_history_consent_supported (str | Unset):
        ssn_verification_supported (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        list[Integration]
    """

    return (
        await asyncio_detailed(
            client=client,
            access_scopes_supported=access_scopes_supported,
            account_selection_supported=account_selection_supported,
            business_accounts_supported=business_accounts_supported,
            card_accounts_supported=card_accounts_supported,
            corporate_accounts_supported=corporate_accounts_supported,
            country=country,
            pending_transactions_supported=pending_transactions_supported,
            private_accounts_supported=private_accounts_supported,
            read_debtor_account_supported=read_debtor_account_supported,
            read_refund_account_supported=read_refund_account_supported,
            separate_continuous_history_consent_supported=separate_continuous_history_consent_supported,
            ssn_verification_supported=ssn_verification_supported,
        )
    ).parsed
