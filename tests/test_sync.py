from datetime import date

from tests.conftest import BANK_A, BANK_B, YNAB_A, YNAB_B, booked

TODAY = date.today().isoformat()


def test_sync_posts_transactions(run, write_config, gocardless, ynab):
    write_config()
    gocardless.accounts[BANK_A] = [booked("2026-01-02", "-5.00"), booked("2026-01-03", "7.50")]

    result = run("sync")

    assert result.exit_code == 0, result.output
    assert "Successfully added 2 transactions" in result.output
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

    assert "added 0 transactions" in result.output
    assert ynab.amounts() == {-5000: 2}


def test_retry_after_partial_failure_does_not_duplicate(run, write_config, gocardless, ynab):
    write_config(account_mappings={BANK_A: YNAB_A, BANK_B: YNAB_B})
    gocardless.accounts = {BANK_A: [booked(TODAY, "-1.00")], BANK_B: [booked(TODAY, "-2.00")]}
    ynab.errors[YNAB_B] = 429
    assert run("sync").exit_code == 1

    ynab.errors.clear()
    assert run("sync").exit_code == 0

    assert ynab.amounts(YNAB_A) == {-1000: 1}
    assert ynab.amounts(YNAB_B) == {-2000: 1}
