from enum import StrEnum


class StatusEnum(StrEnum):
    CR = "CR"
    ER = "ER"
    EX = "EX"
    GA = "GA"
    GC = "GC"
    ID = "ID"
    LN = "LN"
    RJ = "RJ"
    SA = "SA"
    SU = "SU"
    UA = "UA"

    def __str__(self) -> str:
        return str(self.value)
