from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, Self, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.balance_amount_schema import BalanceAmountSchema


T = TypeVar("T", bound="BalanceSchema")


@_attrs_define
class BalanceSchema:
    """BalanceSchema.

    Attributes:
        balance_amount (BalanceAmountSchema): BalanceAmountSchema.
        balance_type (str): balanceType
        credit_limit_included (bool | Unset): creditLimitIncluded
        last_change_date_time (str | Unset): lastChangeDateTime
        reference_date (str | Unset): referenceDate
        last_committed_transaction (str | Unset): lastCommittedTransaction
    """

    balance_amount: BalanceAmountSchema
    balance_type: str
    credit_limit_included: bool | Unset = UNSET
    last_change_date_time: str | Unset = UNSET
    reference_date: str | Unset = UNSET
    last_committed_transaction: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        balance_amount = self.balance_amount.to_dict()

        balance_type = self.balance_type

        credit_limit_included = self.credit_limit_included

        last_change_date_time = self.last_change_date_time

        reference_date = self.reference_date

        last_committed_transaction = self.last_committed_transaction

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "balanceAmount": balance_amount,
                "balanceType": balance_type,
            }
        )
        if credit_limit_included is not UNSET:
            field_dict["creditLimitIncluded"] = credit_limit_included
        if last_change_date_time is not UNSET:
            field_dict["lastChangeDateTime"] = last_change_date_time
        if reference_date is not UNSET:
            field_dict["referenceDate"] = reference_date
        if last_committed_transaction is not UNSET:
            field_dict["lastCommittedTransaction"] = last_committed_transaction

        return field_dict

    @classmethod
    def from_dict(cls, src_dict: Mapping[str, Any]) -> Self:
        from ..models.balance_amount_schema import BalanceAmountSchema

        d = dict(src_dict)
        balance_amount = BalanceAmountSchema.from_dict(d.pop("balanceAmount"))

        balance_type = d.pop("balanceType")

        credit_limit_included = d.pop("creditLimitIncluded", UNSET)

        last_change_date_time = d.pop("lastChangeDateTime", UNSET)

        reference_date = d.pop("referenceDate", UNSET)

        last_committed_transaction = d.pop("lastCommittedTransaction", UNSET)

        balance_schema = cls(
            balance_amount=balance_amount,
            balance_type=balance_type,
            credit_limit_included=credit_limit_included,
            last_change_date_time=last_change_date_time,
            reference_date=reference_date,
            last_committed_transaction=last_committed_transaction,
        )

        balance_schema.additional_properties = d
        return balance_schema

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
