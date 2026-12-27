"""What the two generated API clients have in common."""

import json
from types import ModuleType
from typing import Any

import httpx2

from .errors import ApiError, SyncError

TIMEOUT = httpx2.Timeout(60)


def call(service: str, endpoint: ModuleType, *args: Any, **kwargs: Any) -> Any:
    """Call a generated endpoint and return the parsed response, or raise SyncError."""
    try:
        response = endpoint.sync_detailed(*args, **kwargs)
    except httpx2.HTTPError as e:
        raise SyncError(f"Could not reach {service}: {e or type(e).__name__}") from e
    except (KeyError, TypeError, ValueError) as e:
        raise SyncError(f"{service} sent a response this version does not understand ({type(e).__name__})") from e
    if not 200 <= response.status_code < 300:
        try:
            body = json.loads(response.content)
        except ValueError:
            body = None
        raise ApiError(service, int(response.status_code), body)
    return response.parsed
