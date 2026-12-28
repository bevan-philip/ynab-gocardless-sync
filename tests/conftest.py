"""Fakes for GoCardless and YNAB at the HTTP layer.

Everything above the socket is real, including both API clients. Request
bodies, and everything the fake GoCardless says, are checked against the
published schemas.
"""

import json
import ssl
import tomllib
from collections import Counter
from datetime import date
from pathlib import Path

import httpx2
import pytest
import tomlkit
from click.testing import CliRunner
from jsonschema import Draft202012Validator, FormatChecker

from ynab_sync import cli, config


def validator(schema_file, name):
    schema = json.loads((Path(__file__).parent.parent / "schema" / schema_file).read_text())
    return Draft202012Validator(
        {"$ref": f"#/components/schemas/{name}", "components": schema["components"]},
        format_checker=FormatChecker(),
    )


POST_TRANSACTIONS = validator("ynab-openapi.json", "PostTransactionsWrapper")
PATCH_TRANSACTIONS = validator("ynab-openapi.json", "PatchTransactionsWrapper")
TRANSACTIONS = validator("ynab-openapi.json", "TransactionsResponse")
GOCARDLESS = {
    name: validator("gocardless-openapi.json", name)
    for name in (
        "Account",
        "AccountBalance",
        "AccountDetail",
        "AccountTransactions",
        "ErrorResponse",
        "Integration",
        "JWTObtainPairRequest",
        "Requisition",
        "RequisitionRequest",
        "SpectacularJWTObtain",
        "SpectacularRequisition",
    )
}


def reply(status, name, body):
    """A GoCardless response, checked against the schema so that the fake cannot drift from the API."""
    GOCARDLESS[name].validate(body)
    # Not json=body, which cannot send everything that JSON allows
    return httpx2.Response(status, content=json.dumps(body))


def gocardless_error(status, summary, detail, **fields):
    return status, {"summary": summary, "detail": detail, "status_code": status, **fields}


SSL_CONTEXT = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)

BANK_A = "11111111-0000-4000-8000-000000000000"
BANK_B = "22222222-0000-4000-8000-000000000000"
BANK_NEW = "33333333-0000-4000-8000-000000000000"
REQUISITION = "44444444-0000-4000-8000-000000000000"
NEW_REQUISITION = "55555555-0000-4000-8000-000000000000"

YNAB_A = "aaaaaaaa-0000-4000-8000-000000000000"
YNAB_B = "bbbbbbbb-0000-4000-8000-000000000000"


def booked(date, amount, **fields):
    """A booked transaction as GoCardless returns it."""
    return {
        "bookingDate": date,
        "transactionAmount": {"amount": amount, "currency": "GBP"},
        "remittanceInformationUnstructured": "Shop",
        **fields,
    }


class FakeGoCardless:
    def __init__(self):
        self.institutions = [{"id": "CHASE_GB", "name": "Chase", "bic": "CHASGB2L", "countries": ["GB"], "logo": ""}]
        self.requisitions = {}
        self.accounts = {}  # id -> list of booked transactions
        self.errors = {}  # path prefix -> (status, body)
        self.requests = []

    def link(self, requisition_id, accounts, status="LN"):
        self.requisitions[requisition_id] = {
            "id": requisition_id,
            "status": status,
            "accounts": accounts,
            "institution_id": "CHASE_GB",
            "redirect": "https://localhost",
            "link": f"https://bank.example/{requisition_id}",
        }

    def __call__(self, request):
        path = request.url.path.removeprefix("/api/v2/")
        self.requests.append((request.method, path, dict(request.url.params)))
        if path == "token/new/":
            GOCARDLESS["JWTObtainPairRequest"].validate(json.loads(request.content))
            if json.loads(request.content) != {"secret_id": "id", "secret_key": "key"}:
                return reply(
                    401, "ErrorResponse", gocardless_error(401, "Authentication failed", "No active account found")[1]
                )
            return reply(200, "SpectacularJWTObtain", {"access": "gc-token"})
        if request.headers.get("Authorization") != "Bearer gc-token":
            return reply(401, "ErrorResponse", gocardless_error(401, "Invalid token", "Token is invalid or expired")[1])
        for prefix, (status, body) in self.errors.items():
            if path.startswith(prefix):
                return reply(status, "ErrorResponse", body)

        match path.strip("/").split("/"):
            case ["institutions"]:
                for institution in self.institutions:
                    GOCARDLESS["Integration"].validate(institution)
                return httpx2.Response(200, json=self.institutions)
            case ["requisitions"]:
                GOCARDLESS["RequisitionRequest"].validate(json.loads(request.content))
                self.link(NEW_REQUISITION, [], status="CR")
                return reply(201, "SpectacularRequisition", self.requisitions[NEW_REQUISITION])
            case ["requisitions", id] if id in self.requisitions:
                return reply(200, "Requisition", self.requisitions[id])
            case ["accounts", id] if id in self.accounts:
                return reply(200, "Account", {"id": id, "iban": f"IBAN-{id}", "status": "READY", "owner_name": "Sam"})
            case ["accounts", id, "details"] if id in self.accounts:
                return reply(200, "AccountDetail", {"account": {"name": "Current account", "currency": "GBP"}})
            case ["accounts", id, "balances"] if id in self.accounts:
                balance = {"balanceAmount": {"amount": "12.34", "currency": "GBP"}, "balanceType": "expected"}
                return reply(200, "AccountBalance", {"balances": [balance]})
            case ["accounts", id, "transactions"] if id in self.accounts:
                since = request.url.params["date_from"]
                rows = [t for t in self.accounts[id] if t.get("bookingDate", "9999") >= since]
                return reply(200, "AccountTransactions", {"transactions": {"booked": rows, "pending": []}})
            case _:
                return reply(404, "ErrorResponse", gocardless_error(404, "Not found.", "Not found.")[1])


class FakeYNAB:
    def __init__(self):
        self.rows = []
        self.currency = "GBP"
        self.errors = {}  # YNAB account id, or "DELETE" -> status

    def __call__(self, request):
        if request.headers.get("Authorization") != "Bearer ynab-key":
            return self.error(401, "Unauthorized")
        path = request.url.path.removeprefix("/v1/")
        if path == "plans/plan-1/settings":
            return httpx2.Response(
                200,
                json={
                    "data": {
                        "settings": {
                            "date_format": {"format": "DD/MM/YYYY"},
                            "currency_format": self.currency
                            and {
                                "iso_code": self.currency,
                                "example_format": "123,456.78",
                                "decimal_digits": 2,
                                "decimal_separator": ".",
                                "symbol_first": True,
                                "group_separator": ",",
                                "currency_symbol": "£",
                                "display_symbol": True,
                            },
                        }
                    }
                },
            )
        match request.method, path.split("/"):
            case "GET", ["plans", "plan-1", "accounts", account_id, "transactions"]:
                return self.list(account_id, request.url.params["since_date"])
            case "PATCH", ["plans", "plan-1", "transactions"]:
                return self.update(json.loads(request.content))
            case "DELETE", ["plans", "plan-1", "transactions", id]:
                return self.delete(id)
            case "POST", ["plans", "plan-1", "transactions"]:
                return self.create(json.loads(request.content))
            case _:
                raise AssertionError(request.method, path)

    def create(self, body):
        POST_TRANSACTIONS.validate(body)
        created, duplicates = [], []
        for txn in body["transactions"]:
            if status := self.errors.get(txn["account_id"]):
                return self.error(status, "Try again later")
            import_id = txn.get("import_id")
            known = {(r["account_id"], r.get("import_id")) for r in self.rows + created}
            if import_id and (txn["account_id"], import_id) in known:
                duplicates.append(import_id)
            else:
                defaults = {"approved": False, "cleared": "uncleared", "deleted": False}
                created.append({**defaults, **txn, "id": f"t{len(self.rows) + len(created)}"})
        self.rows += created
        return httpx2.Response(
            201,
            json={
                "data": {
                    "transaction_ids": [r["id"] for r in created],
                    "duplicate_import_ids": duplicates,
                    "server_knowledge": 1,
                }
            },
        )

    def list(self, account_id, since):
        rows = [
            {"subtransactions": [], **r, "account_name": "Current account"}
            for r in self.rows
            if r["account_id"] == account_id and r["date"] >= since and not r["deleted"]
        ]
        body = {"data": {"transactions": rows, "server_knowledge": 1}}
        TRANSACTIONS.validate(body)
        return httpx2.Response(200, json=body)

    def update(self, body):
        PATCH_TRANSACTIONS.validate(body)
        for change in body["transactions"]:
            row = self.row(change["id"])
            split = any(not part["deleted"] for part in row.get("subtransactions", []))
            ignored = {"date", "amount"} if split else set()
            row.update({"approved": False, **{k: v for k, v in change.items() if k not in ignored}})
        return httpx2.Response(
            200, json={"data": {"transaction_ids": [t["id"] for t in body["transactions"]], "server_knowledge": 1}}
        )

    def delete(self, id):
        if status := self.errors.get("DELETE"):
            return self.error(status, "Try again later")
        row = self.row(id)
        row["deleted"] = True
        return httpx2.Response(
            200,
            json={"data": {"transaction": {**row, "account_name": "", "subtransactions": []}, "server_knowledge": 1}},
        )

    def row(self, id):
        [row] = [r for r in self.rows if r["id"] == id and not r["deleted"]]
        return row

    @staticmethod
    def error(status, detail):
        return httpx2.Response(status, json={"error": {"id": str(status), "name": "error", "detail": detail}})

    def amounts(self, account_id=YNAB_A):
        return Counter(r["amount"] for r in self.rows if r["account_id"] == account_id and not r["deleted"])


@pytest.fixture
def gocardless():
    return FakeGoCardless()


@pytest.fixture
def ynab():
    return FakeYNAB()


def route_http(monkeypatch, gocardless, ynab):
    """Send all HTTP to the fakes; an unexpected host is a KeyError."""
    hosts = {"bankaccountdata.gocardless.com": gocardless, "api.ynab.com": ynab}

    def handle(self, request):
        request.read()
        return hosts[request.url.host](request)

    monkeypatch.setattr(httpx2.HTTPTransport, "handle_request", handle)
    # Never used, but each client would spend most of a sync loading certificates into its own
    monkeypatch.setattr(ssl, "create_default_context", lambda *args, **kwargs: SSL_CONTEXT)


def keep_files_in(monkeypatch, directory):
    """Keep the real ~/.ynab_sync out of reach."""
    monkeypatch.setattr(config, "CONFIG_DIR", directory / ".ynab_sync")
    monkeypatch.setattr(config, "CONFIG_FILE", directory / ".ynab_sync" / "config.toml")


@pytest.fixture(autouse=True)
def network(monkeypatch, gocardless, ynab):
    route_http(monkeypatch, gocardless, ynab)


@pytest.fixture(autouse=True)
def config_file(monkeypatch, tmp_path):
    keep_files_in(monkeypatch, tmp_path)
    return config.CONFIG_FILE


def without_none(content):
    return {k: without_none(v) if isinstance(v, dict) else v for k, v in content.items() if v is not None}


@pytest.fixture
def write_config(config_file):
    """Write a configured, linked and mapped config, with overrides."""

    def write(**overrides):
        gocardless_overrides = overrides.pop("gocardless", {})
        content = {
            "sync_start_date": date(2026, 1, 1),
            "ynab": {"api_key": "ynab-key", "budget_id": "plan-1"},
            "gocardless": {
                "secret_id": "id",
                "secret_key": "key",
                "requisition_id": REQUISITION,
                "mapped_requisition_id": REQUISITION,
                **gocardless_overrides,
            },
            "account_mappings": {BANK_A: YNAB_A},
            **overrides,
        }
        config_file.parent.mkdir(exist_ok=True)
        config_file.write_text(tomlkit.dumps(without_none(content)))

    return write


@pytest.fixture
def read_config(config_file):
    return lambda: tomllib.loads(config_file.read_text())


@pytest.fixture
def run():
    """Run a ynab-sync command."""

    def run(*args, input=None):
        result = CliRunner().invoke(cli, args, input=input)
        if result.exception and not isinstance(result.exception, SystemExit):
            raise result.exception
        return result

    return run
