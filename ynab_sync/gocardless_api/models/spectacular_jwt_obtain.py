from __future__ import annotations

from collections.abc import Mapping
from typing import Any, Self, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="SpectacularJWTObtain")


@_attrs_define
class SpectacularJWTObtain:
    """Obtain new JWT pair.

    Attributes:
        access (str | Unset): Your access token
        access_expires (int | Unset): Access token expires in seconds Default: 86400.
        refresh (str | Unset): Your refresh token
        refresh_expires (int | Unset): Refresh token expires in seconds Default: 2592000.
    """

    access: str | Unset = UNSET
    access_expires: int | Unset = 86400
    refresh: str | Unset = UNSET
    refresh_expires: int | Unset = 2592000
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        access = self.access

        access_expires = self.access_expires

        refresh = self.refresh

        refresh_expires = self.refresh_expires

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if access is not UNSET:
            field_dict["access"] = access
        if access_expires is not UNSET:
            field_dict["access_expires"] = access_expires
        if refresh is not UNSET:
            field_dict["refresh"] = refresh
        if refresh_expires is not UNSET:
            field_dict["refresh_expires"] = refresh_expires

        return field_dict

    @classmethod
    def from_dict(cls, src_dict: Mapping[str, Any]) -> Self:
        d = dict(src_dict)
        access = d.pop("access", UNSET)

        access_expires = d.pop("access_expires", UNSET)

        refresh = d.pop("refresh", UNSET)

        refresh_expires = d.pop("refresh_expires", UNSET)

        spectacular_jwt_obtain = cls(
            access=access,
            access_expires=access_expires,
            refresh=refresh,
            refresh_expires=refresh_expires,
        )

        spectacular_jwt_obtain.additional_properties = d
        return spectacular_jwt_obtain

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
