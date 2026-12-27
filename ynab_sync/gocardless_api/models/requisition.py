from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, Self, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.status_enum import StatusEnum
from ..types import UNSET, Unset

T = TypeVar("T", bound="Requisition")


@_attrs_define
class Requisition:
    """RequisitionSerializer.

    Attributes:
        redirect (None | str): redirect URL to your application after end-user authorization with ASPSP
        institution_id (str): an Institution ID for this Requisition
        id (UUID | Unset):
        created (datetime.datetime | None | Unset): The date & time at which the requisition was created.
        status (StatusEnum | Unset):
        agreement (UUID | Unset): EUA associated with this requisition
        reference (str | Unset): additional ID to identify the end user
        accounts (list[UUID] | Unset): array of account IDs retrieved within a scope of this requisition
        user_language (str | Unset): A two-letter country code (ISO 639-1)
        link (str | Unset): link to initiate authorization with Institution Default:
            'https://ob.gocardless.com/psd2/start/3fa85f64-5717-4562-b3fc-2c963f66afa6/SANDBOXFINANCE_SFIN0000'.
        ssn (str | Unset): optional SSN field to verify ownership of the account
        account_selection (bool | Unset): option to enable account selection view for the end user Default: False.
        redirect_immediate (bool | Unset): enable redirect back to the client after account list received Default:
            False.
        transaction_version (int | None | Unset): version of the deduplication configuration used to generate
            internalTransactionId for this requisition. It never changes for this requisition; when the end user reconnects,
            the new requisition uses the latest version. Null if not available
    """

    redirect: None | str
    institution_id: str
    id: UUID | Unset = UNSET
    created: datetime.datetime | None | Unset = UNSET
    status: StatusEnum | Unset = UNSET
    agreement: UUID | Unset = UNSET
    reference: str | Unset = UNSET
    accounts: list[UUID] | Unset = UNSET
    user_language: str | Unset = UNSET
    link: str | Unset = (
        "https://ob.gocardless.com/psd2/start/3fa85f64-5717-4562-b3fc-2c963f66afa6/SANDBOXFINANCE_SFIN0000"
    )
    ssn: str | Unset = UNSET
    account_selection: bool | Unset = False
    redirect_immediate: bool | Unset = False
    transaction_version: int | None | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        redirect: None | str
        redirect = self.redirect

        institution_id = self.institution_id

        id: str | Unset = UNSET
        if not isinstance(self.id, Unset):
            id = str(self.id)

        created: None | str | Unset
        if isinstance(self.created, Unset):
            created = UNSET
        elif isinstance(self.created, datetime.datetime):
            created = self.created.isoformat()
        else:
            created = self.created

        status: str | Unset = UNSET
        if not isinstance(self.status, Unset):
            status = self.status.value

        agreement: str | Unset = UNSET
        if not isinstance(self.agreement, Unset):
            agreement = str(self.agreement)

        reference = self.reference

        accounts: list[str] | Unset = UNSET
        if not isinstance(self.accounts, Unset):
            accounts = []
            for accounts_item_data in self.accounts:
                accounts_item = str(accounts_item_data)
                accounts.append(accounts_item)

        user_language = self.user_language

        link = self.link

        ssn = self.ssn

        account_selection = self.account_selection

        redirect_immediate = self.redirect_immediate

        transaction_version: int | None | Unset
        if isinstance(self.transaction_version, Unset):
            transaction_version = UNSET
        else:
            transaction_version = self.transaction_version

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "redirect": redirect,
                "institution_id": institution_id,
            }
        )
        if id is not UNSET:
            field_dict["id"] = id
        if created is not UNSET:
            field_dict["created"] = created
        if status is not UNSET:
            field_dict["status"] = status
        if agreement is not UNSET:
            field_dict["agreement"] = agreement
        if reference is not UNSET:
            field_dict["reference"] = reference
        if accounts is not UNSET:
            field_dict["accounts"] = accounts
        if user_language is not UNSET:
            field_dict["user_language"] = user_language
        if link is not UNSET:
            field_dict["link"] = link
        if ssn is not UNSET:
            field_dict["ssn"] = ssn
        if account_selection is not UNSET:
            field_dict["account_selection"] = account_selection
        if redirect_immediate is not UNSET:
            field_dict["redirect_immediate"] = redirect_immediate
        if transaction_version is not UNSET:
            field_dict["transaction_version"] = transaction_version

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

        _id = d.pop("id", UNSET)
        id: UUID | Unset
        if isinstance(_id, Unset):
            id = UNSET
        else:
            id = UUID(_id)

        def _parse_created(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                created_type_0 = datetime.datetime.fromisoformat(data)

                return created_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        created = _parse_created(d.pop("created", UNSET))

        _status = d.pop("status", UNSET)
        status: StatusEnum | Unset
        if isinstance(_status, Unset):
            status = UNSET
        else:
            status = StatusEnum(_status)

        _agreement = d.pop("agreement", UNSET)
        agreement: UUID | Unset
        if isinstance(_agreement, Unset):
            agreement = UNSET
        else:
            agreement = UUID(_agreement)

        reference = d.pop("reference", UNSET)

        _accounts = d.pop("accounts", UNSET)
        accounts: list[UUID] | Unset = UNSET
        if _accounts is not UNSET:
            accounts = []
            for accounts_item_data in _accounts:
                accounts_item = UUID(accounts_item_data)

                accounts.append(accounts_item)

        user_language = d.pop("user_language", UNSET)

        link = d.pop("link", UNSET)

        ssn = d.pop("ssn", UNSET)

        account_selection = d.pop("account_selection", UNSET)

        redirect_immediate = d.pop("redirect_immediate", UNSET)

        def _parse_transaction_version(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        transaction_version = _parse_transaction_version(
            d.pop("transaction_version", UNSET)
        )

        requisition = cls(
            redirect=redirect,
            institution_id=institution_id,
            id=id,
            created=created,
            status=status,
            agreement=agreement,
            reference=reference,
            accounts=accounts,
            user_language=user_language,
            link=link,
            ssn=ssn,
            account_selection=account_selection,
            redirect_immediate=redirect_immediate,
            transaction_version=transaction_version,
        )

        requisition.additional_properties = d
        return requisition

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
