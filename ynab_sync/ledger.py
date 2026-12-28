"""Works out how YNAB has to change to agree with the bank again."""

from collections import Counter, defaultdict, deque
from collections.abc import Sequence
from dataclasses import dataclass, field
from datetime import date
from enum import StrEnum

from .transactions import BankTransaction


class State(StrEnum):
    """Where an imported transaction is in its life. It only ever moves down this list."""

    LIVE = "live"  # In YNAB because the bank lists it
    SUPERSEDED = "superseded"  # Replaced by another import, but still to be deleted from YNAB
    REMOVED = "removed"  # Kept, so that its import_id is not used again


@dataclass(eq=False)
class ImportedTransaction:
    """A transaction this tool added to YNAB, as the bank last described it.

    The import_id has the form YNAB:[milliunits]:[date]:[occurrence]. This is
    the format YNAB's own file and direct imports use, so those do not duplicate
    ours.
    """

    import_id: str
    date: date
    amount: int
    payee: str
    bank_id: str | None
    bank_account_id: str  # The account that last listed it
    removed: bool = False  # Kept, so that its import_id is not used again
    replaced: bool = False  # By another import, so it is to be deleted from YNAB, if not removed yet

    @property
    def state(self) -> State:
        if self.removed:
            return State.REMOVED
        return State.SUPERSEDED if self.replaced else State.LIVE

    def update(self, txn: BankTransaction, bank_account_id: str) -> None:
        """Take over how the bank describes it now."""
        self._require(State.LIVE)
        self.date = txn.date
        self.amount = txn.amount
        self.payee = txn.payee
        self.bank_id = txn.bank_id
        self.bank_account_id = bank_account_id

    def supersede(self) -> None:
        """Record that another import has taken its place in YNAB."""
        self._require(State.LIVE)
        self.replaced = True

    def remove(self) -> None:
        """Record that it is no longer in YNAB."""
        self._require(State.LIVE, State.SUPERSEDED)
        self.removed = True

    def _require(self, *states: State) -> None:
        if self.state not in states:
            raise ValueError(f"{self.import_id} is {self.state}")


@dataclass
class Changes:
    new: list[ImportedTransaction] = field(default_factory=list)
    withdrawn: list[ImportedTransaction] = field(default_factory=list)
    # To another date or amount, with what the bank says now
    changed: list[tuple[ImportedTransaction, BankTransaction]] = field(default_factory=list)


def reconcile(
    imported: list[ImportedTransaction],
    booked: list[BankTransaction],
    bank_account_id: str,
    since: date,
) -> Changes:
    """Compare what was imported with what the bank lists from a date onwards.

    The bank's id decides which transactions are the same. Where it is missing
    or repeated, the date, amount and payee do.

    Updates the imported transactions to how the bank describes them now, except
    the changed ones, which depend on what YNAB allows. The new ones are
    returned, not added.
    """
    live = [txn for txn in imported if txn.state == State.LIVE]
    unusable = {None} | _repeated_ids(live) | _repeated_ids(booked)

    known_by_id = {txn.bank_id: txn for txn in live if txn.bank_id not in unusable}
    same_id = {txn: known_by_id[txn.bank_id] for txn in booked if txn.bank_id in known_by_id}
    matches = {txn: known for txn, known in same_id.items() if (txn.date, txn.amount) == (known.date, known.amount)}
    # Not if it is older than what was asked for: the bank may be using an old id again
    changed = {txn: known for txn, known in same_id.items() if txn not in matches and known.date >= since}

    # Of the others, two that both have an id are different transactions
    listed = set(same_id.values())
    unlisted = [known for known in live if known not in listed]
    unknown = [txn for txn in booked if txn not in same_id]
    matches |= _match_content([known for known in unlisted if known.bank_id in unusable], unknown)
    matches |= _match_content(
        [known for known in unlisted if known.bank_id not in unusable],
        [txn for txn in unknown if txn.bank_id in unusable and txn not in matches],
    )
    for txn, known in matches.items():
        known.update(txn, bank_account_id)

    # The bank has dropped the rest, unless it was not asked for them: another
    # account may be connected now, and the first day may be incomplete.
    accounted_for = {*matches.values(), *changed.values()}
    withdrawn = [
        known
        for known in live
        if known not in accounted_for and known.bank_account_id == bank_account_id and known.date > since
    ]
    return Changes(
        new=number([txn for txn in booked if txn not in matches and txn not in changed], imported, bank_account_id),
        withdrawn=withdrawn,
        changed=[(known, txn) for txn, known in changed.items()],
    )


def _repeated_ids(transactions: Sequence[ImportedTransaction | BankTransaction]) -> set[str | None]:
    return {bank_id for bank_id, count in Counter(txn.bank_id for txn in transactions).items() if count > 1}


def _match_content(
    imported: list[ImportedTransaction], booked: list[BankTransaction]
) -> dict[BankTransaction, ImportedTransaction]:
    """Match, one to one, those with the same date, amount and payee."""
    waiting: defaultdict[object, deque[ImportedTransaction]] = defaultdict(deque)
    for known in imported:
        waiting[known.date, known.amount, known.payee].append(known)
    matches: dict[BankTransaction, ImportedTransaction] = {}
    for txn in booked:
        if candidates := waiting[txn.date, txn.amount, txn.payee]:
            matches[txn] = candidates.popleft()
    return matches


def number(
    booked: list[BankTransaction], imported: list[ImportedTransaction], bank_account_id: str
) -> list[ImportedTransaction]:
    """Give each new transaction the next import_id that was never used."""
    occurrences = Counter(txn.import_id.rpartition(":")[0] for txn in imported)
    new = []
    for txn in booked:
        prefix = f"YNAB:{txn.amount}:{txn.date}"
        occurrences[prefix] += 1
        new.append(
            ImportedTransaction(
                import_id=f"{prefix}:{occurrences[prefix]}",
                date=txn.date,
                amount=txn.amount,
                payee=txn.payee,
                bank_id=txn.bank_id,
                bank_account_id=bank_account_id,
            )
        )
    return new
