from __future__ import annotations

from collections.abc import Mapping
from typing import Any, Self, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="Integration")


@_attrs_define
class Integration:
    """Represents an Integration.

    Attributes:
        id (str):
        name (str):
        countries (list[str]):
        logo (str):
        bic (str | Unset):
        transaction_total_days (str | Unset):  Default: '90'.
        transaction_version (int | None | Unset): version of the deduplication configuration that new requisitions for
            this institution will use. If it differs from a requisition's transaction_version, a newer version is available
            and the end user can reconnect to use it. Null if not available
        max_access_valid_for_days (str | Unset):
        max_access_valid_for_days_reconfirmation (str | Unset):
    """

    id: str
    name: str
    countries: list[str]
    logo: str
    bic: str | Unset = UNSET
    transaction_total_days: str | Unset = "90"
    transaction_version: int | None | Unset = UNSET
    max_access_valid_for_days: str | Unset = UNSET
    max_access_valid_for_days_reconfirmation: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = self.id

        name = self.name

        countries = self.countries

        logo = self.logo

        bic = self.bic

        transaction_total_days = self.transaction_total_days

        transaction_version: int | None | Unset
        if isinstance(self.transaction_version, Unset):
            transaction_version = UNSET
        else:
            transaction_version = self.transaction_version

        max_access_valid_for_days = self.max_access_valid_for_days

        max_access_valid_for_days_reconfirmation = (
            self.max_access_valid_for_days_reconfirmation
        )

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "name": name,
                "countries": countries,
                "logo": logo,
            }
        )
        if bic is not UNSET:
            field_dict["bic"] = bic
        if transaction_total_days is not UNSET:
            field_dict["transaction_total_days"] = transaction_total_days
        if transaction_version is not UNSET:
            field_dict["transaction_version"] = transaction_version
        if max_access_valid_for_days is not UNSET:
            field_dict["max_access_valid_for_days"] = max_access_valid_for_days
        if max_access_valid_for_days_reconfirmation is not UNSET:
            field_dict["max_access_valid_for_days_reconfirmation"] = (
                max_access_valid_for_days_reconfirmation
            )

        return field_dict

    @classmethod
    def from_dict(cls, src_dict: Mapping[str, Any]) -> Self:
        d = dict(src_dict)
        id = d.pop("id")

        name = d.pop("name")

        countries = cast(list[str], d.pop("countries"))

        logo = d.pop("logo")

        bic = d.pop("bic", UNSET)

        transaction_total_days = d.pop("transaction_total_days", UNSET)

        def _parse_transaction_version(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        transaction_version = _parse_transaction_version(
            d.pop("transaction_version", UNSET)
        )

        max_access_valid_for_days = d.pop("max_access_valid_for_days", UNSET)

        max_access_valid_for_days_reconfirmation = d.pop(
            "max_access_valid_for_days_reconfirmation", UNSET
        )

        integration = cls(
            id=id,
            name=name,
            countries=countries,
            logo=logo,
            bic=bic,
            transaction_total_days=transaction_total_days,
            transaction_version=transaction_version,
            max_access_valid_for_days=max_access_valid_for_days,
            max_access_valid_for_days_reconfirmation=max_access_valid_for_days_reconfirmation,
        )

        integration.additional_properties = d
        return integration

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
