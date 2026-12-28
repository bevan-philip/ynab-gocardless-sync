from __future__ import annotations

from collections.abc import Mapping
from typing import Any, Self, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="RequisitionRequest")


@_attrs_define
class RequisitionRequest:
    """RequisitionSerializer.

    Attributes:
        redirect (None | str): redirect URL to your application after end-user authorization with ASPSP
        institution_id (str): an Institution ID for this Requisition
        agreement (UUID | Unset): EUA associated with this requisition
        reference (str | Unset): additional ID to identify the end user
        user_language (str | Unset): A two-letter country code (ISO 639-1)
        ssn (str | Unset): optional SSN field to verify ownership of the account
        account_selection (bool | Unset): option to enable account selection view for the end user Default: False.
        redirect_immediate (bool | Unset): enable redirect back to the client after account list received Default:
            False.
    """

    redirect: None | str
    institution_id: str
    agreement: UUID | Unset = UNSET
    reference: str | Unset = UNSET
    user_language: str | Unset = UNSET
    ssn: str | Unset = UNSET
    account_selection: bool | Unset = False
    redirect_immediate: bool | Unset = False
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        redirect: None | str
        redirect = self.redirect

        institution_id = self.institution_id

        agreement: str | Unset = UNSET
        if not isinstance(self.agreement, Unset):
            agreement = str(self.agreement)

        reference = self.reference

        user_language = self.user_language

        ssn = self.ssn

        account_selection = self.account_selection

        redirect_immediate = self.redirect_immediate

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "redirect": redirect,
                "institution_id": institution_id,
            }
        )
        if agreement is not UNSET:
            field_dict["agreement"] = agreement
        if reference is not UNSET:
            field_dict["reference"] = reference
        if user_language is not UNSET:
            field_dict["user_language"] = user_language
        if ssn is not UNSET:
            field_dict["ssn"] = ssn
        if account_selection is not UNSET:
            field_dict["account_selection"] = account_selection
        if redirect_immediate is not UNSET:
            field_dict["redirect_immediate"] = redirect_immediate

        return field_dict

    @classmethod
    def from_dict(cls, src_dict: Mapping[str, Any]) -> Self:
        d = dict(src_dict)

        def _parse_redirect(data: object) -> None | str:
            if data is None:
                return data
            return cast(None | str, data)

        redirect = _parse_redirect(d.pop("redirect"))

        institution_id = d.pop("institution_id")

        _agreement = d.pop("agreement", UNSET)
        agreement: UUID | Unset
        if isinstance(_agreement, Unset):
            agreement = UNSET
        else:
            agreement = UUID(_agreement)

        reference = d.pop("reference", UNSET)

        user_language = d.pop("user_language", UNSET)

        ssn = d.pop("ssn", UNSET)

        account_selection = d.pop("account_selection", UNSET)

        redirect_immediate = d.pop("redirect_immediate", UNSET)

        requisition_request = cls(
            redirect=redirect,
            institution_id=institution_id,
            agreement=agreement,
            reference=reference,
            user_language=user_language,
            ssn=ssn,
            account_selection=account_selection,
            redirect_immediate=redirect_immediate,
        )

        requisition_request.additional_properties = d
        return requisition_request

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
