"""Failures that are reported to the user rather than raised as tracebacks."""

import logging

import click
import httpx2

logger = logging.getLogger(__name__)


class SyncError(click.ClickException):
    """Something the user can act on. Click prints the message and exits with 1."""


def log_and_raise_for_status(response: httpx2.Response) -> None:
    """
    Check the response status and raise an exception if needed.
    If the response indicates an error, log the response content before raising.
    """
    try:
        response.raise_for_status()
    except httpx2.HTTPStatusError as e:
        # Log the error with detailed information
        logger.error(
            f"HTTP Error: {e.response.status_code} {e.response.reason_phrase}\n"
            f"Request URL: {e.response.url}\n"
            f"Request Method: {e.response.request.method}\n"
            f"Request Headers: {e.response.request.headers}\n"
            f"Response Headers: {e.response.headers}\n"
            f"Response Content: {e.response.text}"
        )
        # Re-raise the exception
        raise
