from ynab_sync.transactions import prepare_ynab_transactions


def test_converts_booked_transactions_only():
    bank = {"transactions": {
        "booked": [{
            "bookingDate": "2026-01-02",
            "transactionAmount": {"amount": "-50.25", "currency": "GBP"},
            "remittanceInformationUnstructured": "Grocery Store",
        }],
        "pending": [{"transactionAmount": {"amount": "-1.00", "currency": "GBP"}}],
    }}

    [txn] = prepare_ynab_transactions(bank, "ynab-1")

    assert txn == {
        "account_id": "ynab-1",
        "date": "2026-01-02",
        "amount": -50250,
        "payee_name": "Grocery Store",
    }
