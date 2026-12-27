from enum import StrEnum


class TransactionSummaryBaseDebtTransactionTypeType1(StrEnum):
    BALANCEADJUSTMENT = "balanceAdjustment"
    CHARGE = "charge"
    CREDIT = "credit"
    ESCROW = "escrow"
    FEE = "fee"
    INTEREST = "interest"
    PAYMENT = "payment"
    REFUND = "refund"

    def __str__(self) -> str:
        return str(self.value)
