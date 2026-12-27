from ynab_sync.gocardless_api.models import TransactionSchema
from ynab_sync.transactions import prepare_ynab_transactions


def test_converts_booked_transactions():
    booked = TransactionSchema.from_dict({
        "bookingDate": "2026-01-02",
        "transactionAmount": {"amount": "-50.25", "currency": "GBP"},
        "remittanceInformationUnstructured": "Grocery Store",
    })

    [txn] = prepare_ynab_transactions([booked], "ynab-1")

    assert txn == {
        "account_id": "ynab-1",
        "date": "2026-01-02",
        "amount": -50250,
        "payee_name": "Grocery Store",
    }
