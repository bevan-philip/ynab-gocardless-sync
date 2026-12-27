from enum import StrEnum


class TransactionClearedStatus(StrEnum):
    CLEARED = "cleared"
    RECONCILED = "reconciled"
    UNCLEARED = "uncleared"

    def __str__(self) -> str:
        return str(self.value)
