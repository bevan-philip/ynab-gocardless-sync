"""Syncs a bank account whose transactions change at random, and compares YNAB with what it should then hold."""

import tempfile
from dataclasses import dataclass
from datetime import date, timedelta
from itertools import product
from pathlib import Path
from typing import override

import httpx2
import pytest
from hypothesis import settings
from hypothesis import strategies as st
from hypothesis.stateful import RuleBasedStateMachine, precondition, rule

from tests.conftest import (
    BANK_A,
    BANK_NEW,
    REQUISITION,
    YNAB_A,
    YNAB_B,
    FakeGoCardless,
    FakeYNAB,
    booked,
    keep_files_in,
    route_http,
)
from ynab_sync import sync, transactions
from ynab_sync.config import Config, GoCardlessConfig, YNABConfig
from ynab_sync.store import TransactionStore

# Few enough that transactions often look the same, and all within the lookback, even some days later
DAYS_AGO = st.integers(0, 9)
AMOUNTS = st.sampled_from([-5000, -6000, 7500])


@dataclass(eq=False)
class Purchase:
    """A transaction as the bank has it now, and whether the user deleted it from YNAB."""

    id: str  # Also its payee, to find it in YNAB
    date: str
    amount: int
    deleted: bool = False


def one_of(purchases):
    """Draw from the machine's purchases, in a rule that only runs when there are any."""
    return st.runner().flatmap(lambda machine: st.sampled_from(purchases(machine)))


class SyncMachine(RuleBasedStateMachine):
    def __init__(self):
        super().__init__()
        # Not the fixtures, which are shared by all the runs of a test
        self.monkeypatch = pytest.MonkeyPatch()
        self.directory = tempfile.TemporaryDirectory()
        self.today = date.today()
        machine = self

        class Clock(date):
            @classmethod
            @override
            def today(cls):
                return machine.today

        self.monkeypatch.setattr(sync, "date", Clock)
        self.monkeypatch.setattr(transactions, "date", Clock)
        self.gocardless = FakeGoCardless()
        self.ynab = FakeYNAB()
        self.writes_left = None  # Until YNAB starts to fail
        self.answers_left = None  # Until one from YNAB is lost
        self.bank_account = BANK_A
        self.known = []
        self.listed = []  # By the bank, in its order

        keep_files_in(self.monkeypatch, Path(self.directory.name))
        route_http(self.monkeypatch, self.gocardless, self.unreliable_ynab)
        self.config = Config(
            sync_start_date=self.today - timedelta(days=30),
            ynab=YNABConfig(api_key="ynab-key", budget_id="plan-1"),
            gocardless=GoCardlessConfig(
                secret_id="id", secret_key="key", requisition_id=REQUISITION, mapped_requisition_id=REQUISITION
            ),
            account_mappings={BANK_A: YNAB_A},
        )

    @override
    def teardown(self):
        self.monkeypatch.undo()
        self.directory.cleanup()

    def day(self, days_ago):
        return (self.today - timedelta(days=days_ago)).isoformat()

    def unreliable_ynab(self, request):
        if request.method != "GET" and self.writes_left is not None:
            if not self.writes_left:
                return FakeYNAB.error(429, "Try again later")
            self.writes_left -= 1
        response = self.ynab(request)
        if request.method != "GET" and self.answers_left is not None:
            if not self.answers_left:
                raise httpx2.ReadTimeout("The read operation timed out")
            self.answers_left -= 1
        return response

    def row(self, purchase):
        """Get its row in YNAB, if it has one. A failed sync can leave the one it replaces, too."""
        rows = [r for r in self.ynab.rows if r["payee_name"] == purchase.id and not r["deleted"]]
        return rows[-1] if rows else None

    # What the bank does

    @rule(days_ago=DAYS_AGO, amount=AMOUNTS, position=st.integers(0, 5))
    def book(self, days_ago, amount, position):
        purchase = Purchase(f"purchase-{len(self.known)}", self.day(days_ago), amount)
        self.known.append(purchase)
        self.listed.insert(position, purchase)

    @precondition(lambda self: self.recent(self.listed))
    @rule(purchase=one_of(lambda self: self.recent(self.listed)), days_ago=DAYS_AGO, amount=AMOUNTS)
    def change(self, purchase, days_ago, amount):
        purchase.date, purchase.amount = self.day(days_ago), amount

    @precondition(lambda self: self.recent(self.known))
    @rule(purchase=one_of(lambda self: self.recent(self.known)))
    def withdraw_or_restore(self, purchase):
        if purchase in self.listed:
            self.listed.remove(purchase)
        else:
            self.listed.append(purchase)

    # What the user does in YNAB

    @precondition(lambda self: self.in_ynab())
    @rule(purchase=one_of(lambda self: self.in_ynab()), memo=st.sampled_from(["Lunch", "Gift"]))
    def annotate(self, purchase, memo):
        self.row(purchase)["memo"] = memo

    @precondition(lambda self: self.in_ynab())
    @rule(purchase=one_of(lambda self: self.in_ynab()))
    def split(self, purchase):
        row = self.row(purchase)
        part = {"transaction_id": row["id"], "amount": 0, "deleted": False}
        row["subtransactions"] = [{**part, "id": "s0"}, {**part, "id": "s1"}]

    @precondition(lambda self: self.in_ynab())
    @rule(purchase=one_of(lambda self: self.in_ynab()))
    def reconcile(self, purchase):
        self.row(purchase)["cleared"] = "reconciled"

    @precondition(lambda self: self.in_ynab())
    @rule(purchase=one_of(lambda self: self.in_ynab()))
    def make_transfer(self, purchase):
        self.row(purchase)["transfer_account_id"] = YNAB_B

    @precondition(lambda self: self.in_ynab())
    @rule(purchase=one_of(lambda self: self.in_ynab()))
    def delete(self, purchase):
        self.ynab.delete(self.row(purchase)["id"])
        purchase.deleted = True

    # Syncing

    @rule()
    def sync(self):
        expected, listed = self.expected(), self.asked_for()
        assert not self.run_sync().failures
        assert self.contents() == expected
        if listed:
            assert self.ynab.amounts().total() == len(expected), "Something is in YNAB more than once"

    # Whether a deleted one counts as new, should it come back, depends on how far the sync gets
    @precondition(lambda self: not any(p.deleted and p not in self.listed for p in self.known))
    @rule(writes=st.integers(0, 4))
    def sync_with_failure(self, writes):
        self.writes_left = writes
        self.run_sync()
        self.writes_left = None

    @rule(answers=st.integers(0, 4))
    def sync_again_after_a_lost_answer(self, answers):
        """YNAB does what it was asked, but the sync cannot know."""
        expected = self.expected()
        self.answers_left = answers
        self.run_sync()
        self.answers_left = None
        assert not self.run_sync().failures
        assert self.contents() == expected

    @precondition(lambda self: self.recent(self.listed))
    @rule(days=st.integers(1, 5))
    def pass_days(self, days):
        """Let some days pass after a sync, so that later ones do not ask for the oldest transactions."""
        self.sync()
        self.today += timedelta(days=days)

    @precondition(lambda self: self.recent(self.listed))
    @rule()
    def reconnect(self):
        """Get a new account id for the same bank account."""
        self.sync()
        self.bank_account = BANK_NEW if self.bank_account == BANK_A else BANK_A
        self.config.account_mappings = {self.bank_account: YNAB_A}
        self.sync()

    def run_sync(self):
        self.gocardless.accounts = {
            self.bank_account: [
                booked(p.date, f"{p.amount / 1000:.2f}", transactionId=p.id, creditorName=p.id, debtorName=p.id)
                for p in self.listed
            ]
        }
        return sync.sync_transactions(self.config)

    def has_outdated_split(self, purchase):
        """Whether it is a split that a sync has to replace, because YNAB cannot change those."""
        row = self.row(purchase)
        return (
            row is not None
            and bool(row.get("subtransactions"))
            and not self.is_locked(row)
            and (row["date"], row["amount"]) != (purchase.date, purchase.amount)
        )

    @staticmethod
    def is_locked(row):
        return row.get("cleared") == "reconciled" or bool(row.get("transfer_account_id"))

    def recent(self, purchases):
        """Get those the bank may still do something to. Syncs do not look back far enough for all of them."""
        return [p for p in purchases if p.date >= self.day(9)]

    def asked_for(self):
        """Get what the bank lists of the days that the next sync asks for."""
        last = TransactionStore().last_sync(YNAB_A, self.config.sync_start_date)
        since = (last - timedelta(days=14)).isoformat() if last else ""
        return [p for p in self.listed if p.date >= max(since, str(self.config.sync_start_date))]

    def in_ynab(self):
        return [p for p in self.known if self.row(p)]

    def contents(self):
        """Get the date, amount and memo of everything in YNAB."""
        rows = {p.id: self.row(p) for p in self.in_ynab()}
        return {name: (row["date"], row["amount"], row.get("memo")) for name, row in rows.items()}

    def expected(self):
        """Work out what YNAB should hold after a sync. To be called right before one."""
        expected = self.contents()
        if not self.asked_for():
            return expected
        for purchase in self.known:
            row = self.row(purchase) or {}
            if self.is_locked(row):
                continue
            if purchase not in self.listed:
                expected.pop(purchase.id, None)
                purchase.deleted = False  # Should it come back, it is a new one
            elif not purchase.deleted:
                memo = None if self.has_outdated_split(purchase) else row.get("memo")
                expected[purchase.id] = (purchase.date, purchase.amount, memo)
        return expected


TestSync = SyncMachine.TestCase
TestSync.settings = settings(max_examples=30, stateful_step_count=40, deadline=None)


@pytest.fixture
def machine():
    machine = SyncMachine()
    yield machine
    machine.teardown()


def test_a_failed_sync_is_made_up_for(machine):
    """The machine finds these too, but not in every run."""
    for position in range(4):
        machine.book(3, -5000, position)
    withdrawn, also_withdrawn, *splits = machine.known
    machine.sync()

    machine.withdraw_or_restore(withdrawn)
    machine.withdraw_or_restore(also_withdrawn)
    machine.sync_with_failure(1)  # Deletes the first
    machine.withdraw_or_restore(withdrawn)
    machine.sync()

    for purchase in splits:
        machine.split(purchase)
        machine.change(purchase, 3, -6000)
    machine.sync_with_failure(2)  # Creates both replacements, and deletes the first
    machine.change(splits[0], 3, 7500)
    machine.sync()


def test_a_failed_replacement_is_finished_on_the_first_day_asked_for(machine):
    """What the bank no longer lists on that day is not deleted, but this has to be."""
    machine.config.sync_start_date = machine.today - timedelta(days=3)
    machine.book(3, -5000, 0)
    machine.sync()

    machine.split(machine.known[0])
    machine.change(machine.known[0], 3, -6000)
    machine.sync_with_failure(1)  # Creates the replacement
    machine.sync()


PART = {"id": "s0", "transaction_id": "", "amount": 0, "deleted": False}
TRANSFER_PART = {**PART, "id": "s1", "transfer_account_id": YNAB_B}
BY_THE_USER = {
    "nothing": {},
    "annotated": {"memo": "Lunch", "approved": True},
    "split": {"memo": "Lunch", "subtransactions": [PART]},
    "no longer split": {"memo": "Lunch", "subtransactions": [{**TRANSFER_PART, "deleted": True}]},
    "deleted": {"deleted": True},
    "reconciled": {"cleared": "reconciled"},
    "transfer": {"transfer_account_id": YNAB_B},
    "split with a transfer": {"subtransactions": [PART, TRANSFER_PART]},
}
LEFT_ALONE = {"deleted", "reconciled", "transfer", "split with a transfer"}


def test_every_change_by_the_bank_meets_every_change_by_the_user(machine):
    """All the combinations in one sync, each as a purchase of its own."""
    date, new_date, users_date = machine.day(3), machine.day(2), machine.day(40)
    by_the_bank = [None, *product([date, new_date], [-5000, -6000])]  # Withdrawn, or what it is now
    by_the_user = list(product(BY_THE_USER, [date, users_date], [-5000, -7000]))

    def in_ynab():
        """Get what matters of each row, and fail if a purchase has two."""
        fields = ("date", "amount", "memo", "approved", "cleared")
        rows = [r for r in machine.ynab.rows if not r["deleted"]]
        found = {r["payee_name"]: tuple(r.get(field) for field in fields) for r in rows}
        assert len(found) == len(rows)
        return found

    cases = list(product(by_the_bank, by_the_user))
    for _ in cases:
        machine.book(3, -5000, 0)
    machine.sync()

    expected = {}
    for purchase, (listed, (action, row_date, row_amount)) in zip(machine.known, cases, strict=True):
        row = machine.row(purchase)
        row |= {"date": row_date, "amount": row_amount, **BY_THE_USER[action]}
        kept = (row_date, row_amount, row.get("memo"), row["approved"], row["cleared"])
        if listed is None:
            machine.listed.remove(purchase)
        else:
            purchase.date, purchase.amount = listed

        if action in LEFT_ALONE or listed == (date, -5000):
            if action != "deleted":
                expected[purchase.id] = kept
        elif listed and action == "split":  # Replaced
            expected[purchase.id] = (*listed, None, False, "cleared")
        elif listed:  # Only what the bank changed
            listed_date, listed_amount = listed
            expected[purchase.id] = (
                row_date if listed_date == date else listed_date,
                row_amount if listed_amount == -5000 else listed_amount,
                *kept[2:],
            )

    for _ in range(2):  # The second has nothing left to do
        assert not machine.run_sync().failures
        assert in_ynab() == expected
