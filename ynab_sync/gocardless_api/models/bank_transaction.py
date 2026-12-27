from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, Self, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.transaction_schema import TransactionSchema


T = TypeVar("T", bound="BankTransaction")


@_attrs_define
class BankTransaction:
    """BankTransactionSerializer.

    Attributes:
        booked (list[TransactionSchema]):
        pending (list[TransactionSchema] | Unset):
    """

    booked: list[TransactionSchema]
    pending: list[TransactionSchema] | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        booked = []
        for booked_item_data in self.booked:
            booked_item = booked_item_data.to_dict()
            booked.append(booked_item)

        pending: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.pending, Unset):
            pending = []
            for pending_item_data in self.pending:
                pending_item = pending_item_data.to_dict()
                pending.append(pending_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "booked": booked,
            }
        )
        if pending is not UNSET:
            field_dict["pending"] = pending

        return field_dict

    @classmethod
    def from_dict(cls, src_dict: Mapping[str, Any]) -> Self:
        from ..models.transaction_schema import TransactionSchema

        d = dict(src_dict)
        booked = []
        _booked = d.pop("booked")
        for booked_item_data in _booked:
            booked_item = TransactionSchema.from_dict(booked_item_data)

            booked.append(booked_item)

        _pending = d.pop("pending", UNSET)
        pending: list[TransactionSchema] | Unset = UNSET
        if _pending is not UNSET:
            pending = []
            for pending_item_data in _pending:
                pending_item = TransactionSchema.from_dict(pending_item_data)

                pending.append(pending_item)

        bank_transaction = cls(
            booked=booked,
            pending=pending,
        )

        bank_transaction.additional_properties = d
        return bank_transaction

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
