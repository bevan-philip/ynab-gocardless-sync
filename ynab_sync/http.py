"""What the two generated API clients have in common."""

import json
from collections.abc import Callable
from http import HTTPStatus
from typing import Protocol

import httpx2

from .errors import ApiError, SyncError

TIMEOUT = httpx2.Timeout(60)


class Response[T](Protocol):
    """What the generated endpoints return. Each client has its own class for it."""

    @property
    def status_code(self) -> HTTPStatus: ...
    @property
    def content(self) -> bytes: ...
    @property
    def parsed(self) -> T | None: ...


def call[**P, T](service: str, endpoint: Callable[P, Response[T]], *args: P.args, **kwargs: P.kwargs) -> T:
    """Call a generated sync_detailed function and return the parsed response, or raise SyncError."""
    try:
        response = endpoint(*args, **kwargs)
    except httpx2.HTTPError as e:
        raise SyncError(f"Could not reach {service}: {e or type(e).__name__}") from e
    except (KeyError, TypeError, ValueError) as e:
        raise SyncError(f"{service} sent a response this version does not understand ({type(e).__name__})") from e
    if not response.status_code.is_success:
        try:
            body = json.loads(response.content)
        except ValueError:
            body = None
        raise ApiError(service, response.status_code, body)
    if response.parsed is None:
        # A successful status that the schema does not have
        raise SyncError(f"{service} sent a response this version does not understand (status {response.status_code})")
    return response.parsed
