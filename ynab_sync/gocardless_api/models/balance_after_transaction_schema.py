from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, Self, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.transaction_amount_schema import TransactionAmountSchema


T = TypeVar("T", bound="BalanceAfterTransactionSchema")


@_attrs_define
class BalanceAfterTransactionSchema:
    """BalanceAfterTransactionSchema.

    Attributes:
        balance_amount (TransactionAmountSchema): TransactionAmountSchema.
        balance_type (str): balanceType
    """

    balance_amount: TransactionAmountSchema
    balance_type: str
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        balance_amount = self.balance_amount.to_dict()

        balance_type = self.balance_type

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "balanceAmount": balance_amount,
                "balanceType": balance_type,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls, src_dict: Mapping[str, Any]) -> Self:
        from ..models.transaction_amount_schema import TransactionAmountSchema

        d = dict(src_dict)
        balance_amount = TransactionAmountSchema.from_dict(d.pop("balanceAmount"))

        balance_type = d.pop("balanceType")

        balance_after_transaction_schema = cls(
            balance_amount=balance_amount,
            balance_type=balance_type,
        )

        balance_after_transaction_schema.additional_properties = d
        return balance_after_transaction_schema

    @property
    def additional_keys(self) -> list[str]:
        return list(self.additional_properties.keys())

    def __getitem__(self, key: str) -> Any:
        return self.additional_properties[key]

    def __setitem__(self, key: str, value: Any) -> None:
        self.additional_properties[key] = value

    def __delitem__(self, key: str) -> None:
        del self.additional_properties[key]

    def __contains__(self, key: str) -> bool:
        return key in self.additional_properties
