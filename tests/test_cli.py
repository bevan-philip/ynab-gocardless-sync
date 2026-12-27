import httpx2
import pytest
from click.testing import CliRunner

from tests.conftest import BANK_A, BANK_B, NEW_REQUISITION, REQUISITION, YNAB_A, gocardless_error
from ynab_sync import cli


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
    gocardless.errors[f"accounts/{BANK_A}"] = gocardless_error(429, "Rate limit exceeded", "Try again in 60 seconds", account="secret")

    result = run("sync")

    assert result.exit_code == 1
    assert "GoCardless returned 429: Try again in 60 seconds" in result.output
    assert "secret" not in result.output and f"{BANK_A}/" not in result.output


@pytest.mark.parametrize("response", [
    httpx2.Response(502, text="<html>Bad gateway</html>"),
    httpx2.Response(520, text="Not a standard status"),
    httpx2.Response(200, text="<html>Maintenance</html>"),
    httpx2.Response(200, json=[{"unexpected": True}]),
])
def test_unexpected_responses_are_errors_not_tracebacks(run, write_config, gocardless, monkeypatch, response):
    write_config()
    monkeypatch.setattr(type(gocardless), "__call__", lambda self, request: (
        httpx2.Response(200, json={"access": "gc-token"}) if "token" in request.url.path else response
    ))

    result = run("list-institutions")

    assert result.exit_code == 1 and result.output.startswith("Error: GoCardless")

