from http import HTTPStatus
from typing import Any
from urllib.parse import quote

import httpx2

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.transaction_response import TransactionResponse
from ...types import Response


def _get_kwargs(
    plan_id: str,
    transaction_id: str,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "delete",
        "url": "/plans/{plan_id}/transactions/{transaction_id}".format(
            plan_id=quote(str(plan_id), safe=""),
            transaction_id=quote(str(transaction_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx2.Response
) -> TransactionResponse | None:
    if response.status_code == 200:
        response_200 = TransactionResponse.from_dict(response.json())

        return response_200

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx2.Response
) -> Response[TransactionResponse]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    plan_id: str,
    transaction_id: str,
    *,
    client: AuthenticatedClient | Client,
) -> Response[TransactionResponse]:
    """Delete a transaction

     Deletes a transaction

    Args:
        plan_id (str):
        transaction_id (str):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[TransactionResponse]
    """

    kwargs = _get_kwargs(
        plan_id=plan_id,
        transaction_id=transaction_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    plan_id: str,
    transaction_id: str,
    *,
    client: AuthenticatedClient | Client,
) -> TransactionResponse | None:
    """Delete a transaction

     Deletes a transaction

    Args:
        plan_id (str):
        transaction_id (str):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        TransactionResponse
    """

    return sync_detailed(
        plan_id=plan_id,
        transaction_id=transaction_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    plan_id: str,
    transaction_id: str,
    *,
    client: AuthenticatedClient | Client,
) -> Response[TransactionResponse]:
    """Delete a transaction

     Deletes a transaction

    Args:
        plan_id (str):
        transaction_id (str):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[TransactionResponse]
    """

    kwargs = _get_kwargs(
        plan_id=plan_id,
        transaction_id=transaction_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    plan_id: str,
    transaction_id: str,
    *,
    client: AuthenticatedClient | Client,
) -> TransactionResponse | None:
    """Delete a transaction

     Deletes a transaction

    Args:
        plan_id (str):
        transaction_id (str):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        TransactionResponse
    """

    return (
        await asyncio_detailed(
            plan_id=plan_id,
            transaction_id=transaction_id,
            client=client,
        )
    ).parsed
