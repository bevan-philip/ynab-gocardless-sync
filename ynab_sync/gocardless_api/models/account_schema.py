from __future__ import annotations

from collections.abc import Mapping
from typing import Any, Self, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="AccountSchema")


@_attrs_define
class AccountSchema:
    """AccountSchema.

    Attributes:
        iban (str | Unset): iban
        bban (str | Unset): bban
        pan (str | Unset): pan
        masked_pan (str | Unset): maskedPan
        msisdn (str | Unset): msisdn
        currency (str | Unset): currency
    """

    iban: str | Unset = UNSET
    bban: str | Unset = UNSET
    pan: str | Unset = UNSET
    masked_pan: str | Unset = UNSET
    msisdn: str | Unset = UNSET
    currency: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        iban = self.iban

        bban = self.bban

        pan = self.pan

        masked_pan = self.masked_pan

        msisdn = self.msisdn

        currency = self.currency

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if iban is not UNSET:
            field_dict["iban"] = iban
        if bban is not UNSET:
            field_dict["bban"] = bban
        if pan is not UNSET:
            field_dict["pan"] = pan
        if masked_pan is not UNSET:
            field_dict["maskedPan"] = masked_pan
        if msisdn is not UNSET:
            field_dict["msisdn"] = msisdn
        if currency is not UNSET:
            field_dict["currency"] = currency

        return field_dict

    @classmethod
    def from_dict(cls, src_dict: Mapping[str, Any]) -> Self:
        d = dict(src_dict)
        iban = d.pop("iban", UNSET)

        bban = d.pop("bban", UNSET)

        pan = d.pop("pan", UNSET)

        masked_pan = d.pop("maskedPan", UNSET)

        msisdn = d.pop("msisdn", UNSET)

        currency = d.pop("currency", UNSET)

        account_schema = cls(
            iban=iban,
            bban=bban,
            pan=pan,
            masked_pan=masked_pan,
            msisdn=msisdn,
            currency=currency,
        )

        account_schema.additional_properties = d
        return account_schema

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
