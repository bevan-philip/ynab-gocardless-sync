from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, Self, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.account_schema import AccountSchema
    from ..models.balance_after_transaction_schema import BalanceAfterTransactionSchema
    from ..models.currency_exchange_schema import CurrencyExchangeSchema
    from ..models.transaction_amount_schema import TransactionAmountSchema


T = TypeVar("T", bound="TransactionSchema")


@_attrs_define
class TransactionSchema:
    """TransactionSchema.

    Attributes:
        transaction_amount (TransactionAmountSchema): TransactionAmountSchema.
        transaction_id (str | Unset): transactionId
        entry_reference (str | Unset): entryReference
        end_to_end_id (str | Unset): endToEndId
        mandate_id (str | Unset): mandateId
        check_id (str | Unset): checkId
        creditor_id (str | Unset): creditorId
        booking_date (str | Unset): bookingDate
        value_date (str | Unset): valueDate
        booking_date_time (str | Unset): bookingDateTime
        value_date_time (str | Unset): valueDateTime
        currency_exchange (list[CurrencyExchangeSchema] | Unset):
        creditor_name (str | Unset): creditorName
        creditor_account (AccountSchema | Unset): AccountSchema.
        ultimate_creditor (str | Unset): ultimateCreditor
        debtor_name (str | Unset): debtorName
        debtor_account (AccountSchema | Unset): AccountSchema.
        ultimate_debtor (str | Unset): ultimateDebtor
        remittance_information_unstructured (str | Unset): remittanceInformationUnstructured
        remittance_information_unstructured_array (list[str] | Unset): remittanceInformationUnstructuredArray
        remittance_information_structured (str | Unset): remittanceInformationStructured
        remittance_information_structured_array (list[str] | Unset): remittanceInformationStructuredArray
        additional_information (str | Unset): additionalInformation
        purpose_code (str | Unset): purposeCode
        bank_transaction_code (str | Unset): bankTransactionCode
        proprietary_bank_transaction_code (str | Unset): proprietaryBankTransactionCode
        internal_transaction_id (str | Unset): internalTransactionId
        balance_after_transaction (BalanceAfterTransactionSchema | Unset): BalanceAfterTransactionSchema.
    """

    transaction_amount: TransactionAmountSchema
    transaction_id: str | Unset = UNSET
    entry_reference: str | Unset = UNSET
    end_to_end_id: str | Unset = UNSET
    mandate_id: str | Unset = UNSET
    check_id: str | Unset = UNSET
    creditor_id: str | Unset = UNSET
    booking_date: str | Unset = UNSET
    value_date: str | Unset = UNSET
    booking_date_time: str | Unset = UNSET
    value_date_time: str | Unset = UNSET
    currency_exchange: list[CurrencyExchangeSchema] | Unset = UNSET
    creditor_name: str | Unset = UNSET
    creditor_account: AccountSchema | Unset = UNSET
    ultimate_creditor: str | Unset = UNSET
    debtor_name: str | Unset = UNSET
    debtor_account: AccountSchema | Unset = UNSET
    ultimate_debtor: str | Unset = UNSET
    remittance_information_unstructured: str | Unset = UNSET
    remittance_information_unstructured_array: list[str] | Unset = UNSET
    remittance_information_structured: str | Unset = UNSET
    remittance_information_structured_array: list[str] | Unset = UNSET
    additional_information: str | Unset = UNSET
    purpose_code: str | Unset = UNSET
    bank_transaction_code: str | Unset = UNSET
    proprietary_bank_transaction_code: str | Unset = UNSET
    internal_transaction_id: str | Unset = UNSET
    balance_after_transaction: BalanceAfterTransactionSchema | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        transaction_amount = self.transaction_amount.to_dict()

        transaction_id = self.transaction_id

        entry_reference = self.entry_reference

        end_to_end_id = self.end_to_end_id

        mandate_id = self.mandate_id

        check_id = self.check_id

        creditor_id = self.creditor_id

        booking_date = self.booking_date

        value_date = self.value_date

        booking_date_time = self.booking_date_time

        value_date_time = self.value_date_time

        currency_exchange: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.currency_exchange, Unset):
            currency_exchange = []
            for currency_exchange_item_data in self.currency_exchange:
                currency_exchange_item = currency_exchange_item_data.to_dict()
                currency_exchange.append(currency_exchange_item)

        creditor_name = self.creditor_name

        creditor_account: dict[str, Any] | Unset = UNSET
        if not isinstance(self.creditor_account, Unset):
            creditor_account = self.creditor_account.to_dict()

        ultimate_creditor = self.ultimate_creditor

        debtor_name = self.debtor_name

        debtor_account: dict[str, Any] | Unset = UNSET
        if not isinstance(self.debtor_account, Unset):
            debtor_account = self.debtor_account.to_dict()

        ultimate_debtor = self.ultimate_debtor

        remittance_information_unstructured = self.remittance_information_unstructured

        remittance_information_unstructured_array: list[str] | Unset = UNSET
        if not isinstance(self.remittance_information_unstructured_array, Unset):
            remittance_information_unstructured_array = (
                self.remittance_information_unstructured_array
            )

        remittance_information_structured = self.remittance_information_structured

        remittance_information_structured_array: list[str] | Unset = UNSET
        if not isinstance(self.remittance_information_structured_array, Unset):
            remittance_information_structured_array = (
                self.remittance_information_structured_array
            )

        additional_information = self.additional_information

        purpose_code = self.purpose_code

        bank_transaction_code = self.bank_transaction_code

        proprietary_bank_transaction_code = self.proprietary_bank_transaction_code

        internal_transaction_id = self.internal_transaction_id

        balance_after_transaction: dict[str, Any] | Unset = UNSET
        if not isinstance(self.balance_after_transaction, Unset):
            balance_after_transaction = self.balance_after_transaction.to_dict()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "transactionAmount": transaction_amount,
            }
        )
        if transaction_id is not UNSET:
            field_dict["transactionId"] = transaction_id
        if entry_reference is not UNSET:
            field_dict["entryReference"] = entry_reference
        if end_to_end_id is not UNSET:
            field_dict["endToEndId"] = end_to_end_id
        if mandate_id is not UNSET:
            field_dict["mandateId"] = mandate_id
        if check_id is not UNSET:
            field_dict["checkId"] = check_id
        if creditor_id is not UNSET:
            field_dict["creditorId"] = creditor_id
        if booking_date is not UNSET:
            field_dict["bookingDate"] = booking_date
        if value_date is not UNSET:
            field_dict["valueDate"] = value_date
        if booking_date_time is not UNSET:
            field_dict["bookingDateTime"] = booking_date_time
        if value_date_time is not UNSET:
            field_dict["valueDateTime"] = value_date_time
        if currency_exchange is not UNSET:
            field_dict["currencyExchange"] = currency_exchange
        if creditor_name is not UNSET:
            field_dict["creditorName"] = creditor_name
        if creditor_account is not UNSET:
            field_dict["creditorAccount"] = creditor_account
        if ultimate_creditor is not UNSET:
            field_dict["ultimateCreditor"] = ultimate_creditor
        if debtor_name is not UNSET:
            field_dict["debtorName"] = debtor_name
        if debtor_account is not UNSET:
            field_dict["debtorAccount"] = debtor_account
        if ultimate_debtor is not UNSET:
            field_dict["ultimateDebtor"] = ultimate_debtor
        if remittance_information_unstructured is not UNSET:
            field_dict["remittanceInformationUnstructured"] = (
                remittance_information_unstructured
            )
        if remittance_information_unstructured_array is not UNSET:
            field_dict["remittanceInformationUnstructuredArray"] = (
                remittance_information_unstructured_array
            )
        if remittance_information_structured is not UNSET:
            field_dict["remittanceInformationStructured"] = (
                remittance_information_structured
            )
        if remittance_information_structured_array is not UNSET:
            field_dict["remittanceInformationStructuredArray"] = (
                remittance_information_structured_array
            )
        if additional_information is not UNSET:
            field_dict["additionalInformation"] = additional_information
        if purpose_code is not UNSET:
            field_dict["purposeCode"] = purpose_code
        if bank_transaction_code is not UNSET:
            field_dict["bankTransactionCode"] = bank_transaction_code
        if proprietary_bank_transaction_code is not UNSET:
            field_dict["proprietaryBankTransactionCode"] = (
                proprietary_bank_transaction_code
            )
        if internal_transaction_id is not UNSET:
            field_dict["internalTransactionId"] = internal_transaction_id
        if balance_after_transaction is not UNSET:
            field_dict["balanceAfterTransaction"] = balance_after_transaction

        return field_dict

    @classmethod
    def from_dict(cls, src_dict: Mapping[str, Any]) -> Self:
        from ..models.account_schema import AccountSchema
        from ..models.balance_after_transaction_schema import (
            BalanceAfterTransactionSchema,
        )
        from ..models.currency_exchange_schema import CurrencyExchangeSchema
        from ..models.transaction_amount_schema import TransactionAmountSchema

        d = dict(src_dict)
        transaction_amount = TransactionAmountSchema.from_dict(
            d.pop("transactionAmount")
        )

        transaction_id = d.pop("transactionId", UNSET)

        entry_reference = d.pop("entryReference", UNSET)

        end_to_end_id = d.pop("endToEndId", UNSET)

        mandate_id = d.pop("mandateId", UNSET)

        check_id = d.pop("checkId", UNSET)

        creditor_id = d.pop("creditorId", UNSET)

        booking_date = d.pop("bookingDate", UNSET)

        value_date = d.pop("valueDate", UNSET)

        booking_date_time = d.pop("bookingDateTime", UNSET)

        value_date_time = d.pop("valueDateTime", UNSET)

        _currency_exchange = d.pop("currencyExchange", UNSET)
        currency_exchange: list[CurrencyExchangeSchema] | Unset = UNSET
        if _currency_exchange is not UNSET:
            currency_exchange = []
            for currency_exchange_item_data in _currency_exchange:
                currency_exchange_item = CurrencyExchangeSchema.from_dict(
                    currency_exchange_item_data
                )

                currency_exchange.append(currency_exchange_item)

        creditor_name = d.pop("creditorName", UNSET)

        _creditor_account = d.pop("creditorAccount", UNSET)
        creditor_account: AccountSchema | Unset
        if isinstance(_creditor_account, Unset):
            creditor_account = UNSET
        else:
            creditor_account = AccountSchema.from_dict(_creditor_account)

        ultimate_creditor = d.pop("ultimateCreditor", UNSET)

        debtor_name = d.pop("debtorName", UNSET)

        _debtor_account = d.pop("debtorAccount", UNSET)
        debtor_account: AccountSchema | Unset
        if isinstance(_debtor_account, Unset):
            debtor_account = UNSET
        else:
            debtor_account = AccountSchema.from_dict(_debtor_account)

        ultimate_debtor = d.pop("ultimateDebtor", UNSET)

        remittance_information_unstructured = d.pop(
            "remittanceInformationUnstructured", UNSET
        )

        remittance_information_unstructured_array = cast(
            list[str], d.pop("remittanceInformationUnstructuredArray", UNSET)
        )

        remittance_information_structured = d.pop(
            "remittanceInformationStructured", UNSET
        )

        remittance_information_structured_array = cast(
            list[str], d.pop("remittanceInformationStructuredArray", UNSET)
        )

        additional_information = d.pop("additionalInformation", UNSET)

        purpose_code = d.pop("purposeCode", UNSET)

        bank_transaction_code = d.pop("bankTransactionCode", UNSET)

        proprietary_bank_transaction_code = d.pop(
            "proprietaryBankTransactionCode", UNSET
        )

        internal_transaction_id = d.pop("internalTransactionId", UNSET)

        _balance_after_transaction = d.pop("balanceAfterTransaction", UNSET)
        balance_after_transaction: BalanceAfterTransactionSchema | Unset
        if isinstance(_balance_after_transaction, Unset):
            balance_after_transaction = UNSET
        else:
            balance_after_transaction = BalanceAfterTransactionSchema.from_dict(
                _balance_after_transaction
            )

        transaction_schema = cls(
            transaction_amount=transaction_amount,
            transaction_id=transaction_id,
            entry_reference=entry_reference,
            end_to_end_id=end_to_end_id,
            mandate_id=mandate_id,
            check_id=check_id,
            creditor_id=creditor_id,
            booking_date=booking_date,
            value_date=value_date,
            booking_date_time=booking_date_time,
            value_date_time=value_date_time,
            currency_exchange=currency_exchange,
            creditor_name=creditor_name,
            creditor_account=creditor_account,
            ultimate_creditor=ultimate_creditor,
            debtor_name=debtor_name,
            debtor_account=debtor_account,
            ultimate_debtor=ultimate_debtor,
            remittance_information_unstructured=remittance_information_unstructured,
            remittance_information_unstructured_array=remittance_information_unstructured_array,
            remittance_information_structured=remittance_information_structured,
            remittance_information_structured_array=remittance_information_structured_array,
            additional_information=additional_information,
            purpose_code=purpose_code,
            bank_transaction_code=bank_transaction_code,
            proprietary_bank_transaction_code=proprietary_bank_transaction_code,
            internal_transaction_id=internal_transaction_id,
            balance_after_transaction=balance_after_transaction,
        )

        transaction_schema.additional_properties = d
        return transaction_schema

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
