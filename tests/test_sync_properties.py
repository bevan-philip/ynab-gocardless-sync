"""Syncs a bank account whose transactions change at random, and compares YNAB with what it should then hold."""

import tempfile
from dataclasses import dataclass
from datetime import date, timedelta
from pathlib import Path
from typing import override

import pytest
from hypothesis import settings
from hypothesis import strategies as st
from hypothesis.stateful import RuleBasedStateMachine, rule

from tests.conftest import BANK_A, YNAB_A, FakeGoCardless, FakeYNAB, booked, keep_files_in, route_http
from ynab_sync.sync import sync_transactions

# Few enough that transactions often look the same, and all within the lookback
DAYS_AGO = st.integers(0, 9)
AMOUNTS = st.sampled_from([-5000, -6000, 7500])


@dataclass(eq=False)
class Purchase:
    """A transaction as the bank has it now."""

    id: str  # Also its payee, to find it in YNAB
    date: str
    amount: int


class SyncMachine(RuleBasedStateMachine):
    def __init__(self):
        super().__init__()
        # Not the fixtures, which are shared by all the runs of a test
        self.monkeypatch = pytest.MonkeyPatch()
        self.directory = tempfile.TemporaryDirectory()
        self.today = date.today()
        self.gocardless = FakeGoCardless()
        self.ynab = FakeYNAB()
        self.bank_account = BANK_A
        self.known = []
        self.listed = []  # By the bank, in its order

        keep_files_in(self.monkeypatch, Path(self.directory.name))
        route_http(self.monkeypatch, self.gocardless, self.ynab)
        self.config = {
            "sync_start_date": self.day(30),
            "ynab": {"api_key": "ynab-key", "budget_id": "plan-1"},
            "gocardless": {"secret_id": "id", "secret_key": "key"},
            "account_mappings": {BANK_A: YNAB_A},
            "account_last_sync": {},
        }

    @override
    def teardown(self):
        self.monkeypatch.undo()
        self.directory.cleanup()

    def day(self, days_ago):
        return (self.today - timedelta(days=days_ago)).isoformat()

    def row(self, purchase):
        """Get its row in YNAB, if it has one."""
        rows = [r for r in self.ynab.rows if r["payee_name"] == purchase.id and not r["deleted"]]
        assert len(rows) <= 1, f"{purchase.id} is in YNAB more than once"
        return rows[0] if rows else None

    # What the bank does

    @rule(days_ago=DAYS_AGO, amount=AMOUNTS, position=st.integers(0, 5))
    def book(self, days_ago, amount, position):
        purchase = Purchase(f"purchase-{len(self.known)}", self.day(days_ago), amount)
        self.known.append(purchase)
        self.listed.insert(position, purchase)

    # Syncing

    @rule()
    def sync(self):
        expected = self.expected()
        assert not self.run_sync().failures
        assert self.contents() == expected

    def run_sync(self):
        self.gocardless.accounts = {
            self.bank_account: [
                booked(p.date, f"{p.amount / 1000:.2f}", transactionId=p.id, creditorName=p.id, debtorName=p.id)
                for p in self.listed
            ]
        }
        return sync_transactions(self.config)

    def in_ynab(self):
        return [p for p in self.known if self.row(p)]

    def contents(self):
        """Get the date, amount and memo of everything in YNAB."""
        rows = {p.id: self.row(p) for p in self.in_ynab()}
        return {name: (row["date"], row["amount"], row.get("memo")) for name, row in rows.items()}

    def expected(self):
        """Work out what YNAB should hold after a sync. To be called right before one."""
        return {p.id: (p.date, p.amount, None) for p in self.known}


TestSync = SyncMachine.TestCase
TestSync.settings = settings(max_examples=30, stateful_step_count=40, deadline=None)
