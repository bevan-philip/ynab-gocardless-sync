"""Copies transactions from each mapped bank account into YNAB."""

from collections import Counter
from dataclasses import dataclass, field
from datetime import date, timedelta
from http import HTTPStatus
from typing import Any
from uuid import UUID

import click

from .config import save_config
from .errors import ApiError, SyncError
from .gocardless import GoCardlessClient
from .transactions import prepare_ynab_transactions
from .ynab import ImportResult, YNABClient

UNMAPPED = "unmapped"

# Banks can add transactions days after the date they carry. Import ids make it
# safe to fetch days that have been synced before.
LOOKBACK = timedelta(days=14)


@dataclass
class SyncResult:
    added: int = 0
    duplicates: int = 0
    failures: list[str] = field(default_factory=list)


def sync_transactions(config: dict[str, Any]) -> SyncResult:
    """Sync every mapped account, saving progress after each one.

    An account that fails does not stop the others. Expired bank access does,
    because it affects all accounts and GoCardless suspends those that keep
    failing. It is also a 401 if a single account was closed.
    """
    mappings = {bank: ynab for bank, ynab in config["account_mappings"].items() if ynab != UNMAPPED}
    # Import ids are only unique within one bank account, so two banks feeding
    # one YNAB account would hide each other's transactions.
    if shared := [ynab for ynab, count in Counter(mappings.values()).items() if count > 1]:
        raise SyncError(
            f"More than one bank account is mapped to YNAB account {', '.join(shared)}. "
            "Run 'ynab-sync map-accounts' to fix this."
        )

    result = SyncResult()
    with (
        GoCardlessClient(config["gocardless"]["secret_id"], config["gocardless"]["secret_key"]) as gocardless,
        YNABClient(config["ynab"]["api_key"]) as ynab,
    ):
        plan_id = config["ynab"]["budget_id"]
        currency = ynab.get_currency(plan_id)
        for bank_account_id, ynab_account_id in mappings.items():
            since = _fetch_from(config, ynab_account_id)
            click.echo(f"Fetching transactions for account {bank_account_id} since {since}")
            try:
                imported = _sync_account(gocardless, ynab, plan_id, currency, bank_account_id, ynab_account_id, since)
            except SyncError as e:
                if _access_expired(e):
                    raise SyncError(
                        f"{e.message}\nRun 'ynab-sync add-connection' and then 'ynab-sync map-accounts' to renew it."
                    ) from e
                result.failures.append(f"{bank_account_id}: {e.message}")
                continue
            result.added += imported.added
            result.duplicates += imported.duplicates
            config["account_last_sync"][ynab_account_id] = date.today().isoformat()
            save_config(config)
    return result


def _access_expired(error: SyncError) -> bool:
    return (
        isinstance(error, ApiError)
        and error.service == "GoCardless"
        and error.status == HTTPStatus.UNAUTHORIZED
        and error.type != "AccountInactiveError"
    )


def _fetch_from(config: dict[str, Any], ynab_account_id: str) -> date:
    # Keyed by YNAB account because bank account ids can change on reconnecting.
    # Never earlier than the start date: transactions from before it may be in
    # YNAB without an import id.
    start = date.fromisoformat(config["sync_start_date"])
    last = config["account_last_sync"].get(ynab_account_id)
    if not last:
        return start
    return max(start, date.fromisoformat(last) - LOOKBACK)


def _sync_account(  # noqa: PLR0913, PLR0917 -- only split off to be one step in the loop above
    gocardless: GoCardlessClient,
    ynab: YNABClient,
    plan_id: str,
    currency: str | None,
    bank_account_id: str,
    ynab_account_id: str,
    since: date,
) -> ImportResult:
    try:
        account_id = UUID(ynab_account_id)
    except ValueError:
        raise SyncError(
            f"{ynab_account_id!r} is not a YNAB account ID. Run 'ynab-sync map-accounts' to fix this."
        ) from None
    bank_transactions = gocardless.get_booked_transactions(bank_account_id, date_from=since)
    transactions = prepare_ynab_transactions(bank_transactions, account_id, currency)
    if not transactions:
        return ImportResult(added=0, duplicates=0)
    return ynab.create_transactions(plan_id, transactions)
