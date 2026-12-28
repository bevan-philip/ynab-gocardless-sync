from __future__ import annotations

from collections.abc import Mapping
from typing import Any, Self, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="CurrencyExchangeSchema")


@_attrs_define
class CurrencyExchangeSchema:
    """CurrencyExchangeSchema.

    Attributes:
        source_currency (str | Unset): sourceCurrency
        exchange_rate (str | Unset): exchangeRate
        unit_currency (str | Unset): unitCurrency
        target_currency (str | Unset): targetCurrency
        quotation_date (str | Unset): quotationDate
        contract_identification (str | Unset): contractIdentification
    """

    source_currency: str | Unset = UNSET
    exchange_rate: str | Unset = UNSET
    unit_currency: str | Unset = UNSET
    target_currency: str | Unset = UNSET
    quotation_date: str | Unset = UNSET
    contract_identification: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        source_currency = self.source_currency

        exchange_rate = self.exchange_rate

        unit_currency = self.unit_currency

        target_currency = self.target_currency

        quotation_date = self.quotation_date

        contract_identification = self.contract_identification

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if source_currency is not UNSET:
            field_dict["sourceCurrency"] = source_currency
        if exchange_rate is not UNSET:
            field_dict["exchangeRate"] = exchange_rate
        if unit_currency is not UNSET:
            field_dict["unitCurrency"] = unit_currency
        if target_currency is not UNSET:
            field_dict["targetCurrency"] = target_currency
        if quotation_date is not UNSET:
            field_dict["quotationDate"] = quotation_date
        if contract_identification is not UNSET:
            field_dict["contractIdentification"] = contract_identification

        return field_dict

    @classmethod
    def from_dict(cls, src_dict: Mapping[str, Any]) -> Self:
        d = dict(src_dict)
        source_currency = d.pop("sourceCurrency", UNSET)

        exchange_rate = d.pop("exchangeRate", UNSET)

        unit_currency = d.pop("unitCurrency", UNSET)

        target_currency = d.pop("targetCurrency", UNSET)

        quotation_date = d.pop("quotationDate", UNSET)

        contract_identification = d.pop("contractIdentification", UNSET)

        currency_exchange_schema = cls(
            source_currency=source_currency,
            exchange_rate=exchange_rate,
            unit_currency=unit_currency,
            target_currency=target_currency,
            quotation_date=quotation_date,
            contract_identification=contract_identification,
        )

        currency_exchange_schema.additional_properties = d
        return currency_exchange_schema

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
