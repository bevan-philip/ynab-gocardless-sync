from enum import StrEnum


class TransactionFlagColorType2Type1(StrEnum):
    BLUE = "blue"
    GREEN = "green"
    ORANGE = "orange"
    PURPLE = "purple"
    RED = "red"
    VALUE_6 = ""
    YELLOW = "yellow"

    def __str__(self) -> str:
        return str(self.value)
