from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, Self, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.additional_account_data_schema import AdditionalAccountDataSchema
    from ..models.owner_address_structured_schema import OwnerAddressStructuredSchema


T = TypeVar("T", bound="DetailSchema")


@_attrs_define
class DetailSchema:
    """DetailSchema.

    Attributes:
        resource_id (str | Unset): resourceId
        iban (str | Unset): iban
        bban (str | Unset): bban
        scan (str | Unset): SortCodeAccountNumber returned by some UK banks (6 digit Sort Code and 8 digit Account
            Number)
        msisdn (str | Unset): msisdn
        currency (str | Unset): currency
        owner_name (str | Unset): ownerName
        name (str | Unset): name
        display_name (str | Unset): displayName
        product (str | Unset): product
        cash_account_type (str | Unset): cashAccountType
        status (str | Unset): status
        bic (str | Unset): bic
        linked_accounts (str | Unset): linkedAccounts
        masked_pan (str | Unset): maskedPan
        usage (str | Unset): usage
        details (str | Unset): details
        owner_address_unstructured (list[str] | Unset): ownerAddressUnstructured
        owner_address_structured (OwnerAddressStructuredSchema | Unset): OwnerAddressStructuredSchema.
        additional_account_data (AdditionalAccountDataSchema | Unset): AdditionalAccountDataSchema.
    """

    resource_id: str | Unset = UNSET
    iban: str | Unset = UNSET
    bban: str | Unset = UNSET
    scan: str | Unset = UNSET
    msisdn: str | Unset = UNSET
    currency: str | Unset = UNSET
    owner_name: str | Unset = UNSET
    name: str | Unset = UNSET
    display_name: str | Unset = UNSET
    product: str | Unset = UNSET
    cash_account_type: str | Unset = UNSET
    status: str | Unset = UNSET
    bic: str | Unset = UNSET
    linked_accounts: str | Unset = UNSET
    masked_pan: str | Unset = UNSET
    usage: str | Unset = UNSET
    details: str | Unset = UNSET
    owner_address_unstructured: list[str] | Unset = UNSET
    owner_address_structured: OwnerAddressStructuredSchema | Unset = UNSET
    additional_account_data: AdditionalAccountDataSchema | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        resource_id = self.resource_id

        iban = self.iban

        bban = self.bban

        scan = self.scan

        msisdn = self.msisdn

        currency = self.currency

        owner_name = self.owner_name

        name = self.name

        display_name = self.display_name

        product = self.product

        cash_account_type = self.cash_account_type

        status = self.status

        bic = self.bic

        linked_accounts = self.linked_accounts

        masked_pan = self.masked_pan

        usage = self.usage

        details = self.details

        owner_address_unstructured: list[str] | Unset = UNSET
        if not isinstance(self.owner_address_unstructured, Unset):
            owner_address_unstructured = self.owner_address_unstructured

        owner_address_structured: dict[str, Any] | Unset = UNSET
        if not isinstance(self.owner_address_structured, Unset):
            owner_address_structured = self.owner_address_structured.to_dict()

        additional_account_data: dict[str, Any] | Unset = UNSET
        if not isinstance(self.additional_account_data, Unset):
            additional_account_data = self.additional_account_data.to_dict()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if resource_id is not UNSET:
            field_dict["resourceId"] = resource_id
        if iban is not UNSET:
            field_dict["iban"] = iban
        if bban is not UNSET:
            field_dict["bban"] = bban
        if scan is not UNSET:
            field_dict["scan"] = scan
        if msisdn is not UNSET:
            field_dict["msisdn"] = msisdn
        if currency is not UNSET:
            field_dict["currency"] = currency
        if owner_name is not UNSET:
            field_dict["ownerName"] = owner_name
        if name is not UNSET:
            field_dict["name"] = name
        if display_name is not UNSET:
            field_dict["displayName"] = display_name
        if product is not UNSET:
            field_dict["product"] = product
        if cash_account_type is not UNSET:
            field_dict["cashAccountType"] = cash_account_type
        if status is not UNSET:
            field_dict["status"] = status
        if bic is not UNSET:
            field_dict["bic"] = bic
        if linked_accounts is not UNSET:
            field_dict["linkedAccounts"] = linked_accounts
        if masked_pan is not UNSET:
            field_dict["maskedPan"] = masked_pan
        if usage is not UNSET:
            field_dict["usage"] = usage
        if details is not UNSET:
            field_dict["details"] = details
        if owner_address_unstructured is not UNSET:
            field_dict["ownerAddressUnstructured"] = owner_address_unstructured
        if owner_address_structured is not UNSET:
            field_dict["ownerAddressStructured"] = owner_address_structured
        if additional_account_data is not UNSET:
            field_dict["additionalAccountData"] = additional_account_data

        return field_dict

    @classmethod
    def from_dict(cls, src_dict: Mapping[str, Any]) -> Self:
        from ..models.additional_account_data_schema import AdditionalAccountDataSchema
        from ..models.owner_address_structured_schema import (
            OwnerAddressStructuredSchema,
        )

        d = dict(src_dict)
        resource_id = d.pop("resourceId", UNSET)

        iban = d.pop("iban", UNSET)

        bban = d.pop("bban", UNSET)

        scan = d.pop("scan", UNSET)

        msisdn = d.pop("msisdn", UNSET)

        currency = d.pop("currency", UNSET)

        owner_name = d.pop("ownerName", UNSET)

        name = d.pop("name", UNSET)

        display_name = d.pop("displayName", UNSET)

        product = d.pop("product", UNSET)

        cash_account_type = d.pop("cashAccountType", UNSET)

        status = d.pop("status", UNSET)

        bic = d.pop("bic", UNSET)

        linked_accounts = d.pop("linkedAccounts", UNSET)

        masked_pan = d.pop("maskedPan", UNSET)

        usage = d.pop("usage", UNSET)

        details = d.pop("details", UNSET)

        owner_address_unstructured = cast(
            list[str], d.pop("ownerAddressUnstructured", UNSET)
        )

        _owner_address_structured = d.pop("ownerAddressStructured", UNSET)
        owner_address_structured: OwnerAddressStructuredSchema | Unset
        if isinstance(_owner_address_structured, Unset):
            owner_address_structured = UNSET
        else:
            owner_address_structured = OwnerAddressStructuredSchema.from_dict(
                _owner_address_structured
            )

        _additional_account_data = d.pop("additionalAccountData", UNSET)
        additional_account_data: AdditionalAccountDataSchema | Unset
        if isinstance(_additional_account_data, Unset):
            additional_account_data = UNSET
        else:
            additional_account_data = AdditionalAccountDataSchema.from_dict(
                _additional_account_data
            )

        detail_schema = cls(
            resource_id=resource_id,
            iban=iban,
            bban=bban,
            scan=scan,
            msisdn=msisdn,
            currency=currency,
            owner_name=owner_name,
            name=name,
            display_name=display_name,
            product=product,
            cash_account_type=cash_account_type,
            status=status,
            bic=bic,
            linked_accounts=linked_accounts,
            masked_pan=masked_pan,
            usage=usage,
            details=details,
            owner_address_unstructured=owner_address_unstructured,
            owner_address_structured=owner_address_structured,
            additional_account_data=additional_account_data,
        )

        detail_schema.additional_properties = d
        return detail_schema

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
