from tests.conftest import BANK_A, YNAB_A, booked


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
