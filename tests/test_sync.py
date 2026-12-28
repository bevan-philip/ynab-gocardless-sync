from datetime import date, timedelta

import pytest

from tests.conftest import BANK_A, BANK_B, YNAB_A, YNAB_B, booked, gocardless_error
from ynab_sync.store import TransactionStore

TODAY = date.today().isoformat()


def record_sync(start, day):
    TransactionStore().record_sync(YNAB_A, date.fromisoformat(start), date.fromisoformat(day))


def last_sync(account, start="2026-01-01"):
    day = TransactionStore().last_sync(account, date.fromisoformat(start))
    return day and day.isoformat()


def days_ago(days):
    return (date.today() - timedelta(days=days)).isoformat()


def test_sync_posts_transactions(run, write_config, gocardless, ynab):
    write_config()
    gocardless.accounts[BANK_A] = [booked("2026-01-02", "-5.00"), booked("2026-01-03", "7.50")]

    result = run("sync")

    assert result.exit_code == 0, result.output
    assert "Added 2 transactions" in result.output
    assert ynab.amounts() == {-5000: 1, 7500: 1}


def test_ynab_errors_are_reported(run, write_config, gocardless, ynab):
    write_config()
    gocardless.accounts[BANK_A] = [booked("2026-01-02", "-5.00")]
    ynab.errors[YNAB_A] = 429

    result = run("sync")

    assert result.exit_code == 1
    assert "YNAB returned 429: Try again later" in result.output


def test_syncing_again_adds_nothing(run, write_config, gocardless, ynab):
    write_config()
    gocardless.accounts[BANK_A] = [booked(TODAY, "-5.00"), booked(TODAY, "-5.00")]

    run("sync")
    result = run("sync")

    assert "Added 0 transactions to YNAB (2 were already there)" in result.output
    assert ynab.amounts() == {-5000: 2}


def test_payees_stay_right_when_the_bank_adds_a_twin(run, write_config, gocardless, ynab):
    write_config()
    cafe, bakery = (booked(TODAY, "-5.00", creditorName=name) for name in ("Cafe", "Bakery"))
    gocardless.accounts[BANK_A] = [cafe]
    run("sync")

    gocardless.accounts[BANK_A] = [bakery, cafe]
    run("sync")

    assert [r["payee_name"] for r in ynab.rows] == ["Cafe", "Bakery"]


def test_adopts_what_was_imported_before_there_was_a_database(run, write_config, config_file, gocardless, ynab):
    write_config()
    gocardless.accounts[BANK_A] = [booked(TODAY, "-5.00"), booked(TODAY, "-5.00")]
    run("sync")
    (config_file.parent / "transactions.db").unlink()

    result = run("sync")

    assert "Added 0 transactions to YNAB (2 were already there)" in result.output
    gocardless.accounts[BANK_A].append(booked(TODAY, "-5.00"))
    run("sync")
    assert ynab.amounts() == {-5000: 3}


@pytest.fixture
def imported(run, write_config, gocardless):
    """Two transactions that the bank listed and a sync imported."""
    write_config(sync_start_date=days_ago(10))
    transactions = [booked(days_ago(3), "-5.00", transactionId="1"), booked(days_ago(3), "-1.00")]
    gocardless.accounts[BANK_A] = transactions.copy()
    run("sync")
    return transactions


def test_deletes_what_the_bank_withdrew(imported, run, gocardless, ynab):
    gocardless.accounts[BANK_A] = imported[1:]
    assert "Deleted 1 transactions" in run("sync").output
    assert ynab.amounts() == {-1000: 1}
    assert "Deleted" not in run("sync").output

    gocardless.accounts[BANK_A] = imported
    run("sync")
    assert ynab.amounts() == {-5000: 1, -1000: 1}


def test_updates_what_the_bank_changed_and_keeps_the_rest(imported, run, gocardless, ynab):
    ynab.rows[0] |= {"memo": "Lunch", "approved": True, "date": days_ago(4)}
    before = dict(ynab.rows[0])
    gocardless.accounts[BANK_A] = [booked(days_ago(3), "-6.00", transactionId="1"), imported[1]]

    result = run("sync")

    assert "Updated 1 transactions" in result.output and "Added 0" in result.output
    assert ynab.rows[0] == {**before, "amount": -6000}  # Not the date, which the user chose

    gocardless.accounts[BANK_A] = [booked(days_ago(2), "-6.00", transactionId="1"), imported[1]]
    run("sync")
    assert ynab.rows[0] == {**before, "amount": -6000, "date": days_ago(2)}
    assert "Updated" not in run("sync").output
    assert ynab.amounts() == {-6000: 1, -1000: 1}

    gocardless.accounts[BANK_A] = imported[1:]
    run("sync")
    assert ynab.amounts() == {-1000: 1}


def test_changes_to_reconciled_transactions_are_only_reported(imported, run, gocardless, ynab):
    ynab.rows[0]["cleared"] = "reconciled"
    gocardless.accounts[BANK_A] = [booked(days_ago(3), "-6.00", transactionId="1"), imported[1]]

    assert "(-5.00) to" in run("sync").output
    assert "Please check it" not in run("sync").output

    assert ynab.amounts() == {-5000: 1, -1000: 1}


def test_changes_do_not_bring_back_what_the_user_deleted(imported, run, gocardless, ynab):
    ynab.delete("t0")
    gocardless.accounts[BANK_A] = [booked(days_ago(3), "-6.00", transactionId="1"), imported[1]]

    run("sync")

    assert ynab.amounts() == {-1000: 1}


@pytest.mark.parametrize("failure", [None, YNAB_A, "DELETE"])
def test_changed_splits_are_replaced(imported, run, gocardless, ynab, failure):
    part = {"transaction_id": "t0", "amount": -2500, "deleted": False}
    ynab.rows[0]["subtransactions"] = [{**part, "id": "s0"}, {**part, "id": "s1"}]
    gocardless.accounts[BANK_A] = [booked(days_ago(3), "-6.00", transactionId="1"), imported[1]]
    output = ""
    if failure:
        ynab.errors[failure] = 429
        result = run("sync")
        assert result.exit_code == 1
        output = result.output
        ynab.errors.clear()

    output += run("sync").output
    assert "Please split it again" in output and "no longer lists" not in output
    assert "Deleted" not in run("sync").output

    assert ynab.amounts() == {-6000: 1, -1000: 1}


def test_a_failed_replacement_is_repeated(imported, run, gocardless, ynab):
    gocardless.accounts[BANK_A] = [booked(days_ago(2), "-5.00"), imported[1]]
    ynab.errors[YNAB_A] = 429
    assert run("sync").exit_code == 1

    ynab.errors.clear()
    assert run("sync").exit_code == 0

    assert ynab.amounts() == {-5000: 1, -1000: 1}


def test_accepts_that_the_user_deleted_it_first(imported, run, gocardless, ynab):
    gocardless.accounts[BANK_A] = imported[1:]
    ynab.delete("t0")

    result = run("sync")

    assert result.exit_code == 0, result.output
    assert ynab.amounts() == {-1000: 1}


def test_keeps_and_reports_reconciled_transactions(imported, run, gocardless, ynab):
    gocardless.accounts[BANK_A] = imported[1:]
    ynab.rows[0]["cleared"] = "reconciled"

    result = run("sync")

    assert "no longer lists 'Shop'" in result.output and "(-5.00)" in result.output
    assert ynab.amounts() == {-5000: 1, -1000: 1}


def test_an_empty_list_deletes_nothing(imported, run, gocardless, ynab):
    gocardless.accounts[BANK_A] = []

    run("sync")

    assert ynab.amounts() == {-5000: 1, -1000: 1}


def test_retry_after_partial_failure_does_not_duplicate(run, write_config, gocardless, ynab):
    write_config(account_mappings={BANK_A: YNAB_A, BANK_B: YNAB_B})
    gocardless.accounts = {BANK_A: [booked(TODAY, "-1.00")], BANK_B: [booked(TODAY, "-2.00")]}
    ynab.errors[YNAB_A] = 429
    assert run("sync").exit_code == 1
    assert last_sync(YNAB_A) is None and last_sync(YNAB_B) == TODAY

    ynab.errors.clear()
    assert run("sync").exit_code == 0

    assert ynab.amounts(YNAB_A) == {-1000: 1}
    assert ynab.amounts(YNAB_B) == {-2000: 1}


def test_transactions_the_bank_adds_late_are_imported(run, write_config, gocardless, ynab):
    write_config(sync_start_date=days_ago(60))
    record_sync(days_ago(60), days_ago(1))
    gocardless.accounts[BANK_A] = [booked(days_ago(10), "-5.00"), booked(days_ago(30), "-9.00")]

    run("sync")

    assert ynab.amounts() == {-5000: 1}


def test_starts_again_from_the_start_date_until_the_bank_lists_something(run, write_config, gocardless, ynab):
    write_config(sync_start_date=days_ago(60))
    gocardless.accounts[BANK_A] = []
    assert run("sync").exit_code == 0
    assert last_sync(YNAB_A, days_ago(60)) is None

    gocardless.accounts[BANK_A] = [booked(days_ago(30), "-9.00")]
    run("sync")
    assert ynab.amounts() == {-9000: 1}
    assert last_sync(YNAB_A, days_ago(60)) == TODAY


def test_an_empty_list_later_on_still_counts_as_synced(run, write_config, gocardless):
    write_config(sync_start_date=days_ago(60))
    record_sync(days_ago(60), days_ago(20))
    gocardless.accounts[BANK_A] = []

    run("sync")

    assert last_sync(YNAB_A, days_ago(60)) == TODAY


def test_never_fetches_from_before_the_start_date(run, write_config, gocardless):
    write_config(sync_start_date=days_ago(3))
    record_sync(days_ago(3), days_ago(1))
    gocardless.accounts[BANK_A] = []

    run("sync")

    assert gocardless.requests[-1][2] == {"date_from": days_ago(3)}


def test_expired_access_stops_the_sync_and_explains(run, write_config, gocardless):
    write_config(account_mappings={BANK_A: YNAB_A, BANK_B: YNAB_B})
    gocardless.errors["accounts/"] = gocardless_error(
        401, "Couldn't update account transactions", "Access has expired", type="AccessExpiredError"
    )

    result = run("sync")

    assert result.exit_code == 1
    assert "Access has expired" in result.output and "add-connection" in result.output
    assert len([path for _, path, _ in gocardless.requests if path.startswith("accounts/")]) == 1
    assert last_sync(YNAB_A) is None


def test_closed_account_does_not_stop_the_others(run, write_config, gocardless, ynab):
    write_config(account_mappings={BANK_A: YNAB_A, BANK_B: YNAB_B})
    gocardless.accounts[BANK_B] = [booked(TODAY, "-2.00")]
    gocardless.errors[f"accounts/{BANK_A}"] = gocardless_error(
        401, "Couldn't update account transactions", "Account no longer exists.", type="AccountInactiveError"
    )

    result = run("sync")

    assert result.exit_code == 1 and "Account no longer exists." in result.output
    assert ynab.amounts(YNAB_B) == {-2000: 1}


def test_half_an_emoji_does_not_stop_the_sync(run, write_config, gocardless, ynab):
    write_config()
    gocardless.accounts[BANK_A] = [booked(TODAY, "-5.00", creditorName="Cafe \ud83c", transactionId="1\ud83c")]

    assert "Added 1" in run("sync").output
    assert "Added 0" in run("sync").output
    assert [r["payee_name"] for r in ynab.rows] == ["Cafe ?"]


@pytest.mark.parametrize("unreadable", [booked("soon", "-1.00"), booked(TODAY, "NaN")])
def test_an_unreadable_transaction_only_stops_its_own_account(run, write_config, gocardless, ynab, unreadable):
    write_config(account_mappings={BANK_A: YNAB_A, BANK_B: YNAB_B})
    gocardless.accounts = {BANK_A: [booked(TODAY, "-1.00")], BANK_B: [booked(TODAY, "-2.00")]}
    run("sync")

    gocardless.accounts[BANK_A] = [unreadable]
    gocardless.accounts[BANK_B].append(booked(TODAY, "-3.00"))
    result = run("sync")

    assert result.exit_code == 1 and f"{BANK_A}: has a transaction with a" in result.output
    assert ynab.amounts(YNAB_A) == {-1000: 1}  # Not taken for withdrawn
    assert ynab.amounts(YNAB_B) == {-2000: 1, -3000: 1}


def test_refuses_two_bank_accounts_in_one_ynab_account(run, write_config, gocardless):
    write_config(account_mappings={BANK_A: YNAB_A, BANK_B: YNAB_A})

    result = run("sync")

    assert result.exit_code == 1 and "More than one bank account" in result.output
    assert gocardless.requests == []


def test_refuses_transactions_in_another_currency(run, write_config, gocardless, ynab):
    write_config()
    ynab.currency = "EUR"
    gocardless.accounts[BANK_A] = [booked(TODAY, "-5.00")]

    result = run("sync")

    assert result.exit_code == 1
    assert "has GBP transactions, but the YNAB plan is in EUR" in result.output
    assert ynab.rows == []


def test_syncs_when_the_plan_has_no_currency(run, write_config, gocardless, ynab):
    write_config()
    ynab.currency = None
    gocardless.accounts[BANK_A] = [booked(TODAY, "-5.00")]

    assert run("sync").exit_code == 0
    assert ynab.amounts() == {-5000: 1}
