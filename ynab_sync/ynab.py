"""The parts of the YNAB API this tool uses."""

import httpx2
from typing import List, Dict, Any
from dataclasses import dataclass, field

from .errors import log_and_raise_for_status

@dataclass
class YNABClient:
    api_key: str
    BASE_URL: str = "https://api.ynab.com/v1"

    headers: Dict[str, str] = field(default_factory=lambda: { "Content-Type": "application/json" })
    client: httpx2.AsyncClient = field(default_factory=lambda: httpx2.AsyncClient(timeout=None))

    def __post_init__(self):
        self.headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json"
        }
    
    async def create_transactions(self, budget_id: str, transactions: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Create transactions in YNAB."""
        response = await self.client.post(
            f"{self.BASE_URL}/budgets/{budget_id}/transactions",
            headers=self.headers,
            json={"transactions": transactions}
        )
        log_and_raise_for_status(response)
        return response.json()
