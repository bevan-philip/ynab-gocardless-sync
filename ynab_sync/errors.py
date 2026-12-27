"""Failures that are reported to the user rather than raised as tracebacks."""

from typing import Any

import click


class SyncError(click.ClickException):
    """Something the user can act on. Click prints the message and exits with 1."""


class ApiError(SyncError):
    """An API answered with an error status.

    Shows only the status and the API's own description of the problem.
    Headers, URLs and full bodies hold account ids and bank data.
    """

    def __init__(self, service: str, status: int, body: Any = None):
        # YNAB nests its errors under "error"; GoCardless does not
        body = body if isinstance(body, dict) else {}
        error = body["error"] if isinstance(body.get("error"), dict) else body
        detail = error.get("detail") or error.get("summary")
        super().__init__(f"{service} returned {status}" + (f": {detail}" if detail else ""))
        self.service = service
        self.status = status
        self.type = error.get("type")
