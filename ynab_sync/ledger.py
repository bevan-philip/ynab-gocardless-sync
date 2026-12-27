"""Works out how YNAB has to change to agree with the bank again."""

from collections import Counter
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
    imported: list[ImportedTransaction],  # noqa: ARG001 -- not compared yet
    booked: list[BankTransaction],
    bank_account_id: str,
    since: date,  # noqa: ARG001
) -> Changes:
    """Compare what was imported with what the bank lists from a date onwards.

    So far, takes everything for new and leaves it to YNAB to skip known import_ids.
    """
    occurrences: Counter[tuple[int, date]] = Counter()
    changes = Changes()
    for txn in booked:
        occurrences[txn.amount, txn.date] += 1
        changes.new.append(
            ImportedTransaction(
                import_id=f"YNAB:{txn.amount}:{txn.date}:{occurrences[txn.amount, txn.date]}",
                date=txn.date,
                amount=txn.amount,
                payee=txn.payee,
                bank_id=txn.bank_id,
                bank_account_id=bank_account_id,
            )
        )
    return changes
