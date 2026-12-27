from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, Self, TypeVar
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="Account")


@_attrs_define
class Account:
    """AccountSerializer.

    Attributes:
        id (UUID | Unset): The ID of this Account, used to refer to this account in other API calls.
        created (datetime.datetime | Unset): The date & time at which the account object was created.
        last_accessed (datetime.datetime | Unset): The date & time at which the account object was last accessed.
        iban (str | Unset): The Account IBAN
        bban (str | Unset): The Account BBAN
        status (str | Unset): The processing status of this account.
        institution_id (str | Unset): The ASPSP associated with this account.
        owner_name (str | Unset): The name of the account owner.
        name (str | Unset): The name of account.
    """

    id: UUID | Unset = UNSET
    created: datetime.datetime | Unset = UNSET
    last_accessed: datetime.datetime | Unset = UNSET
    iban: str | Unset = UNSET
    bban: str | Unset = UNSET
    status: str | Unset = UNSET
    institution_id: str | Unset = UNSET
    owner_name: str | Unset = UNSET
    name: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id: str | Unset = UNSET
        if not isinstance(self.id, Unset):
            id = str(self.id)

        created: str | Unset = UNSET
        if not isinstance(self.created, Unset):
            created = self.created.isoformat()

        last_accessed: str | Unset = UNSET
        if not isinstance(self.last_accessed, Unset):
            last_accessed = self.last_accessed.isoformat()

        iban = self.iban

        bban = self.bban

        status = self.status

        institution_id = self.institution_id

        owner_name = self.owner_name

        name = self.name

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if id is not UNSET:
            field_dict["id"] = id
        if created is not UNSET:
            field_dict["created"] = created
        if last_accessed is not UNSET:
            field_dict["last_accessed"] = last_accessed
        if iban is not UNSET:
            field_dict["iban"] = iban
        if bban is not UNSET:
            field_dict["bban"] = bban
        if status is not UNSET:
            field_dict["status"] = status
        if institution_id is not UNSET:
            field_dict["institution_id"] = institution_id
        if owner_name is not UNSET:
            field_dict["owner_name"] = owner_name
        if name is not UNSET:
            field_dict["name"] = name

        return field_dict

    @classmethod
    def from_dict(cls, src_dict: Mapping[str, Any]) -> Self:
        d = dict(src_dict)
        _id = d.pop("id", UNSET)
        id: UUID | Unset
        if isinstance(_id, Unset):
            id = UNSET
        else:
            id = UUID(_id)

        _created = d.pop("created", UNSET)
        created: datetime.datetime | Unset
        if isinstance(_created, Unset):
            created = UNSET
        else:
            created = datetime.datetime.fromisoformat(_created)

        _last_accessed = d.pop("last_accessed", UNSET)
        last_accessed: datetime.datetime | Unset
        if isinstance(_last_accessed, Unset):
            last_accessed = UNSET
        else:
            last_accessed = datetime.datetime.fromisoformat(_last_accessed)

        iban = d.pop("iban", UNSET)

        bban = d.pop("bban", UNSET)

        status = d.pop("status", UNSET)

        institution_id = d.pop("institution_id", UNSET)

        owner_name = d.pop("owner_name", UNSET)

        name = d.pop("name", UNSET)

        account = cls(
            id=id,
            created=created,
            last_accessed=last_accessed,
            iban=iban,
            bban=bban,
            status=status,
            institution_id=institution_id,
            owner_name=owner_name,
            name=name,
        )

        account.additional_properties = d
        return account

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
