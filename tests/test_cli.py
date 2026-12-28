from datetime import date

import httpx2
import pytest
from click.testing import CliRunner

from tests.conftest import (
    BANK_A,
    BANK_B,
    BANK_NEW,
    NEW_REQUISITION,
    REQUISITION,
    YNAB_A,
    booked,
    gocardless_error,
)
from ynab_sync import cli

TODAY = date.today().isoformat()


def test_help_lists_every_command():
    result = CliRunner().invoke(cli, ["--help"])

    assert result.exit_code == 0
    for command in ("configure", "list-institutions", "add-connection", "map-accounts", "sync"):
        assert command in result.output


def test_commands_authenticate_with_gocardless(run, write_config, gocardless):
    write_config(gocardless={"requisition_id": None})
    gocardless.link(NEW_REQUISITION, [])

    assert "CHASE_GB" in run("list-institutions").output
    assert "https://bank.example/" + NEW_REQUISITION in run("add-connection", input="gb\n1\n").output


def test_map_accounts_makes_several_requests_on_one_client(run, write_config, read_config, gocardless):
    write_config(account_mappings=None)
    gocardless.accounts = {BANK_A: [], BANK_B: []}
    gocardless.link(REQUISITION, [BANK_A, BANK_B])

    result = run("map-accounts", input=f"{YNAB_A}\nunmapped\n")

    assert result.exit_code == 0, result.output
    assert read_config()["account_mappings"] == {BANK_A: YNAB_A, BANK_B: "unmapped"}
    assert [path for _, path, _ in gocardless.requests].count("token/new/") == 1


def test_errors_show_the_reason_but_not_the_response(run, write_config, gocardless):
    write_config()
    gocardless.errors[f"accounts/{BANK_A}"] = gocardless_error(
        429, "Rate limit exceeded", "Try again in 60 seconds", account="secret"
    )

    result = run("sync")

    assert result.exit_code == 1
    assert "GoCardless returned 429: Try again in 60 seconds" in result.output
    assert "secret" not in result.output and f"{BANK_A}/" not in result.output


@pytest.mark.parametrize(
    "response",
    [
        httpx2.Response(502, text="<html>Bad gateway</html>"),
        httpx2.Response(520, text="Not a standard status"),
        httpx2.Response(204),
        httpx2.Response(200, text="<html>Maintenance</html>"),
        httpx2.Response(200, json=[{"unexpected": True}]),
    ],
)
def test_unexpected_responses_are_errors_not_tracebacks(run, write_config, gocardless, monkeypatch, response):
    write_config()
    monkeypatch.setattr(
        type(gocardless),
        "__call__",
        lambda self, request: (
            httpx2.Response(200, json={"access": "gc-token"}) if "token" in request.url.path else response
        ),
    )

    result = run("list-institutions")

    assert result.exit_code == 1 and result.output.startswith("Error: GoCardless")


def test_configure_from_scratch(run, read_config):
    result = run("configure", input="ynab-key\nplan-1\nid\nkey\nyesterday\n2026-01-01\n")

    assert result.exit_code == 0, result.output
    assert "is not a date" in result.output
    config = read_config()
    assert config["ynab"] == {"api_key": "ynab-key", "budget_id": "plan-1"}
    assert config["gocardless"] == {"secret_id": "id", "secret_key": "key"}
    assert config["sync_start_date"] == date(2026, 1, 1)


def test_configure_keeps_current_values_without_showing_secrets(run, write_config, read_config):
    write_config(ynab={"api_key": "hunter2", "budget_id": "plan-1"})
    before = read_config()

    result = run("configure", input="\n" * 5)

    assert result.exit_code == 0, result.output
    assert "hunter2" not in result.output
    assert read_config() == before


def test_changing_the_start_date_syncs_again_from_there(run, write_config, gocardless):
    write_config()
    gocardless.accounts[BANK_A] = [booked("2026-01-02", "-5.00")]
    run("sync")

    run("configure", input="\n" * 4 + "2025-12-01\n")
    run("sync")

    assert gocardless.requests[-1][2] == {"date_from": "2025-12-01"}


def test_add_connection_keeps_a_live_connection_by_default(run, write_config, read_config, gocardless):
    write_config()
    gocardless.link(REQUISITION, [BANK_A])

    result = run("add-connection", input="\n")

    assert "Using existing bank connection" in result.output
    assert read_config()["gocardless"]["requisition_id"] == REQUISITION


def test_add_connection_replaces_an_expired_connection(run, write_config, read_config, gocardless):
    write_config()
    gocardless.link(REQUISITION, [BANK_A], status="EX")

    result = run("add-connection", input="gb\n1\n")

    assert "has expired" in result.output
    assert read_config()["gocardless"]["requisition_id"] == NEW_REQUISITION
    assert read_config()["account_mappings"] == {BANK_A: YNAB_A}


@pytest.mark.parametrize(
    ("status", "problem"),
    [("EX", "has expired"), ("RJ", "was rejected"), ("SU", "was suspended"), ("GC", "was never completed")],
)
def test_a_connection_that_cannot_be_used_is_explained(run, write_config, gocardless, status, problem):
    write_config()
    gocardless.link(REQUISITION, [BANK_A], status=status)  # Even if it still lists accounts

    result = run("map-accounts")

    assert result.exit_code == 1
    assert f"Your bank connection {problem}" in result.output and "add-connection" in result.output
    assert ("https://bank.example/" in result.output) == (status == "GC")
    assert not [path for _, path, _ in gocardless.requests if path.startswith("accounts/")]
    assert f"{problem}. Creating a new one" in run("add-connection", input="gb\n1\n").output


def test_a_connection_that_no_longer_exists_is_replaced(run, write_config, read_config):
    write_config()

    assert "no longer exists. Creating a new one" in run("add-connection", input="gb\n1\n").output
    assert read_config()["gocardless"]["requisition_id"] == NEW_REQUISITION


def test_map_accounts_needs_a_connection_with_accounts(run, write_config, gocardless):
    write_config()
    gocardless.link(REQUISITION, [])

    result = run("map-accounts")

    assert result.exit_code == 1 and "has no accounts" in result.output


def test_add_connection_does_not_discard_a_connection_it_cannot_check(run, write_config, read_config, gocardless):
    write_config()
    gocardless.errors[f"requisitions/{REQUISITION}"] = gocardless_error(
        503, "Service unavailable", "Institution service unavailable."
    )
    before = read_config()

    result = run("add-connection", input="gb\n1\n")

    assert result.exit_code == 1 and "503" in result.output
    assert read_config() == before


def test_aborting_a_new_connection_keeps_the_old_one(run, write_config, read_config, gocardless):
    write_config()
    gocardless.link(REQUISITION, [BANK_A])
    before = read_config()

    assert run("add-connection", input="y\n").exit_code == 1
    assert read_config() == before


def test_map_accounts_describes_accounts_and_keeps_mappings_on_enter(run, write_config, read_config, gocardless):
    write_config()
    gocardless.accounts = {BANK_A: []}
    gocardless.link(REQUISITION, [BANK_A])

    result = run("map-accounts", input="\n")

    assert "Name: Current account" in result.output and "Balance: 12.34 GBP" in result.output
    assert read_config()["account_mappings"] == {BANK_A: YNAB_A}


def test_map_accounts_drops_accounts_of_the_previous_connection(run, write_config, read_config, gocardless):
    write_config(gocardless={"requisition_id": NEW_REQUISITION})
    gocardless.accounts = {BANK_NEW: []}
    gocardless.link(NEW_REQUISITION, [BANK_NEW])

    run("map-accounts", input=f"{YNAB_A}\n")

    assert read_config()["account_mappings"] == {BANK_NEW: YNAB_A}


@pytest.mark.parametrize("mapped", [{}, {"mapped_requisition_id": REQUISITION}])  # Older versions did not save it
def test_sync_waits_until_the_accounts_of_a_new_connection_are_mapped(run, write_config, gocardless, ynab, mapped):
    write_config(gocardless=mapped)
    gocardless.accounts = {BANK_A: [booked(TODAY, "-5.00")]}
    assert run("sync").exit_code == 0

    gocardless.link(REQUISITION, [BANK_A], status="EX")
    run("add-connection", input="gb\n1\n")
    requests = len(gocardless.requests)
    result = run("sync")

    assert result.exit_code == 1 and "run 'ynab-sync map-accounts'" in result.output
    assert len(gocardless.requests) == requests

    gocardless.accounts = {BANK_NEW: [booked(TODAY, "-5.00"), booked(TODAY, "7.50")]}
    gocardless.link(NEW_REQUISITION, [BANK_NEW])
    run("map-accounts", input=f"{YNAB_A}\n")

    assert run("sync").exit_code == 0
    assert ynab.amounts() == {-5000: 1, 7500: 1}


def test_map_accounts_rejects_unusable_ids(run, write_config, read_config, gocardless):
    write_config(account_mappings=None)
    gocardless.accounts = {BANK_A: [], BANK_B: []}
    gocardless.link(REQUISITION, [BANK_A, BANK_B])

    result = run("map-accounts", input=f"Current\n{YNAB_A}\n{YNAB_A}\nunmapped\n")

    assert "looks like" in result.output and "already mapped" in result.output
    assert read_config()["account_mappings"] == {BANK_A: YNAB_A, BANK_B: "unmapped"}


def test_map_accounts_works_when_the_bank_limits_details(run, write_config, gocardless):
    write_config()
    gocardless.accounts = {BANK_A: []}
    gocardless.link(REQUISITION, [BANK_A])
    limit = gocardless_error(429, "Rate limit exceeded", "Try again in 60 seconds")
    gocardless.errors = {f"accounts/{BANK_A}/details": limit, f"accounts/{BANK_A}/balances": limit}

    result = run("map-accounts", input="\n")

    assert result.exit_code == 0 and "Name: Sam" in result.output


@pytest.mark.parametrize(
    "missing",
    [
        {"ynab": {}},
        {"gocardless": {"secret_id": None}},
        {"gocardless": {"requisition_id": None}},
        {"account_mappings": None},
    ],
)
def test_sync_fails_when_setup_is_incomplete(run, write_config, missing):
    write_config(**missing)

    result = run("sync")

    assert result.exit_code == 1
    assert "Please run 'ynab-sync" in result.output


def test_verbose_shows_requests_but_not_credentials(run, write_config, gocardless):
    write_config()

    assert "institutions/" not in run("list-institutions").output
    output = run("-vv", "list-institutions").output

    assert "institutions/" in output
    assert "gc-token" not in output
