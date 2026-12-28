from __future__ import annotations

from collections.abc import Mapping
from typing import Any, Self, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="OwnerAddressStructuredSchema")


@_attrs_define
class OwnerAddressStructuredSchema:
    """OwnerAddressStructuredSchema.

    Attributes:
        street_name (str | Unset): streetName
        building_number (str | Unset): buildingNumber
        town_name (str | Unset): townName
        post_code (str | Unset): postCode
        country (str | Unset): country
    """

    street_name: str | Unset = UNSET
    building_number: str | Unset = UNSET
    town_name: str | Unset = UNSET
    post_code: str | Unset = UNSET
    country: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        street_name = self.street_name

        building_number = self.building_number

        town_name = self.town_name

        post_code = self.post_code

        country = self.country

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if street_name is not UNSET:
            field_dict["streetName"] = street_name
        if building_number is not UNSET:
            field_dict["buildingNumber"] = building_number
        if town_name is not UNSET:
            field_dict["townName"] = town_name
        if post_code is not UNSET:
            field_dict["postCode"] = post_code
        if country is not UNSET:
            field_dict["country"] = country

        return field_dict

    @classmethod
    def from_dict(cls, src_dict: Mapping[str, Any]) -> Self:
        d = dict(src_dict)
        street_name = d.pop("streetName", UNSET)

        building_number = d.pop("buildingNumber", UNSET)

        town_name = d.pop("townName", UNSET)

        post_code = d.pop("postCode", UNSET)

        country = d.pop("country", UNSET)

        owner_address_structured_schema = cls(
            street_name=street_name,
            building_number=building_number,
            town_name=town_name,
            post_code=post_code,
            country=country,
        )

        owner_address_structured_schema.additional_properties = d
        return owner_address_structured_schema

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
