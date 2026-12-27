from __future__ import annotations

from collections.abc import Mapping
from typing import Any, Self, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="AdditionalAccountDataSchema")


@_attrs_define
class AdditionalAccountDataSchema:
    """AdditionalAccountDataSchema.

    Attributes:
        secondary_identification (str | Unset): secondaryIdentification
    """

    secondary_identification: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        secondary_identification = self.secondary_identification

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if secondary_identification is not UNSET:
            field_dict["secondaryIdentification"] = secondary_identification

        return field_dict

    @classmethod
    def from_dict(cls, src_dict: Mapping[str, Any]) -> Self:
        d = dict(src_dict)
        secondary_identification = d.pop("secondaryIdentification", UNSET)

        additional_account_data_schema = cls(
            secondary_identification=secondary_identification,
        )

        additional_account_data_schema.additional_properties = d
        return additional_account_data_schema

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
