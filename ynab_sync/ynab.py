"""The parts of the YNAB API this tool uses."""

from typing import Any

import httpx2

from .errors import ApiError, SyncError
from .http import TIMEOUT

BASE_URL = "https://api.ynab.com/v1"


class YNABClient:
    def __init__(self, api_key: str):
        self._headers = {"Authorization": f"Bearer {api_key}"}

    def create_transactions(self, budget_id: str, transactions: list[dict[str, Any]]) -> dict[str, Any]:
        """Create transactions in YNAB."""
        try:
            response = httpx2.post(
                f"{BASE_URL}/budgets/{budget_id}/transactions",
                headers=self._headers,
                json={"transactions": transactions},
                timeout=TIMEOUT,
            )
        except httpx2.HTTPError as e:
            raise SyncError(f"Could not reach YNAB: {e or type(e).__name__}") from e
        if not response.is_success:
            raise ApiError("YNAB", response.status_code)
        return response.json()
