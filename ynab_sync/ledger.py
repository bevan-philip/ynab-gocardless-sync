"""Works out how YNAB has to change to agree with the bank again."""

from collections import Counter, defaultdict, deque
from collections.abc import Sequence
from dataclasses import dataclass, field
from datetime import date

from .transactions import BankTransaction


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


@dataclass
class Changes:
    new: list[ImportedTransaction] = field(default_factory=list)
    withdrawn: list[ImportedTransaction] = field(default_factory=list)


def reconcile(
    imported: list[ImportedTransaction],
    booked: list[BankTransaction],
    bank_account_id: str,
    since: date,
) -> Changes:
    """Compare what was imported with what the bank lists from a date onwards.

    The bank's id decides which transactions are the same. Where it is missing
    or repeated, the date, amount and payee do. A transaction whose date or
    amount changed counts as withdrawn, and the changed one as new.

    Updates the imported transactions to how the bank describes them now. The
    new ones are returned, not added.
    """
    live = [txn for txn in imported if not txn.removed]
    unusable = {None} | _repeated_ids(live) | _repeated_ids(booked)

    known_by_id = {txn.bank_id: txn for txn in live if txn.bank_id not in unusable}
    same_id = {txn: known_by_id[txn.bank_id] for txn in booked if txn.bank_id in known_by_id}
    changed = {known for txn, known in same_id.items() if (txn.date, txn.amount) != (known.date, known.amount)}
    matches = {txn: known for txn, known in same_id.items() if known not in changed}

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
        _update(known, txn, bank_account_id)

    # The bank has dropped the rest, unless it was not asked for them: another
    # account may be connected now, and the first day may be incomplete.
    matched = set(matches.values())
    withdrawn = [
        known
        for known in live
        if known not in matched
        and known.bank_account_id == bank_account_id
        and (known.date > since or (known.date == since and known in changed))
    ]
    new = [txn for txn in booked if txn not in matches]
    return Changes(new=_number(new, imported, bank_account_id), withdrawn=withdrawn)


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


def _update(known: ImportedTransaction, txn: BankTransaction, bank_account_id: str) -> None:
    known.payee = txn.payee
    known.bank_id = txn.bank_id
    known.bank_account_id = bank_account_id


def _number(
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
