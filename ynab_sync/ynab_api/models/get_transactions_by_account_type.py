from enum import StrEnum


class GetTransactionsByAccountType(StrEnum):
    UNAPPROVED = "unapproved"
    UNCATEGORIZED = "uncategorized"

    def __str__(self) -> str:
        return str(self.value)
