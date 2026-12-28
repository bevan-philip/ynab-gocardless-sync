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
from .ledger import ImportedTransaction, State, number, reconcile
from .store import TransactionStore
from .transactions import BankTransaction, read_bank_transactions
from .ynab import ExistingTransaction, ImportResult, TransactionUpdate, YNABClient
from .ynab_api.models import NewTransaction, TransactionClearedStatus

UNMAPPED = "unmapped"

# Banks can add transactions days after the date they carry. Import ids make it
# safe to fetch days that have been synced before.
LOOKBACK = timedelta(days=14)

# How much earlier the user may have dated a transaction in YNAB than the bank
# did, for it still to be found there.
USER_MOVED = timedelta(days=365)


@dataclass
class SyncResult:
    added: int = 0
    duplicates: int = 0
    updated: int = 0
    deleted: int = 0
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
    store = TransactionStore()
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
                imported = _sync_account(
                    gocardless, ynab, store, plan_id, currency, bank_account_id, ynab_account_id, since
                )
            except SyncError as e:
                if _access_expired(e):
                    raise SyncError(
                        f"{e.message}\nRun 'ynab-sync add-connection' and then 'ynab-sync map-accounts' to renew it."
                    ) from e
                result.failures.append(f"{bank_account_id}: {e.message}")
                continue
            if imported is None:
                if ynab_account_id not in config["account_last_sync"]:
                    # The bank may not have caught up with the new connection. From
                    # today on, the lookback would miss most of what it adds later.
                    continue
                imported = SyncResult()
            result.added += imported.added
            result.duplicates += imported.duplicates
            result.updated += imported.updated
            result.deleted += imported.deleted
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
    store: TransactionStore,
    plan_id: str,
    currency: str | None,
    bank_account_id: str,
    ynab_account_id: str,
    since: date,
) -> SyncResult | None:
    """Sync one account. Returns None if the bank listed nothing for it."""
    try:
        account_id = UUID(ynab_account_id)
    except ValueError:
        raise SyncError(
            f"{ynab_account_id!r} is not a YNAB account ID. Run 'ynab-sync map-accounts' to fix this."
        ) from None
    booked = read_bank_transactions(gocardless.get_booked_transactions(bank_account_id, date_from=since), currency)
    if not booked:
        return None  # Even if there were some before: too much to delete on the strength of nothing

    imported = store.load(ynab_account_id)
    changes = reconcile(imported, booked, bank_account_id, since)
    existing = {}
    leftover = [txn for txn in imported if txn.state == State.SUPERSEDED]  # By a sync that then failed
    if changes.withdrawn or changes.changed or leftover:
        existing = ynab.get_transactions(plan_id, ynab_account_id, since - USER_MOVED)
    updates, splits = _plan_updates(changes.changed, existing, bank_account_id)
    new = changes.new + number([txn for _, txn in splits], imported + changes.new, bank_account_id)

    # Each step is only recorded once YNAB has accepted it. If one fails, those
    # before it are still saved: the bank may list something else by the next
    # sync, which has to start from what is in YNAB.
    try:
        created = _create(ynab, plan_id, account_id, new)
        imported += new
        for known, _ in splits:
            known.supersede()
        if updates:
            ynab.update_transactions(plan_id, [update for _, _, update in updates])
        for known, txn, _ in updates:
            known.update(txn, bank_account_id)
        deleted = _delete(ynab, plan_id, existing, changes.withdrawn)
        _delete(ynab, plan_id, existing, leftover + [known for known, _ in splits])
    finally:
        store.save(ynab_account_id, imported)

    return SyncResult(
        added=created.added,
        duplicates=len(booked) - len(new) + created.duplicates,
        updated=len(updates),
        deleted=deleted,
    )


def _plan_updates(
    changed: list[tuple[ImportedTransaction, BankTransaction]],
    existing: dict[str, ExistingTransaction],
    bank_account_id: str,
) -> tuple[
    list[tuple[ImportedTransaction, BankTransaction, TransactionUpdate]],
    list[tuple[ImportedTransaction, BankTransaction]],
]:
    """Sort changed transactions into those YNAB can update, and splits, which have to be replaced.

    Takes over the change right away for those that need nothing done in YNAB.
    """
    updates = []
    splits = []
    for known, txn in changed:
        found = existing.get(known.import_id)
        change = f"The bank changed {_describe(known)} to {txn.date} ({txn.amount / 1000:.2f})."
        if found and found.locked:
            click.echo(
                f"{change} It was kept as it is in YNAB because it is reconciled or a transfer. Please check it."
            )
        elif found and found.split:
            click.echo(f"{change} It was replaced in YNAB, which cannot change splits. Please split it again.")
            splits.append((known, txn))
            continue
        elif found:  # Otherwise the user has deleted it
            update = TransactionUpdate(
                transaction=found,
                # Only what the bank changed, as the user may have changed the other
                date=txn.date if txn.date != known.date else None,
                amount=txn.amount if txn.amount != known.amount else None,
            )
            updates.append((known, txn, update))
            continue
        known.update(txn, bank_account_id)
    return updates, splits


def _describe(txn: ImportedTransaction) -> str:
    return f"{txn.payee!r} of {txn.date} ({txn.amount / 1000:.2f})"


def _create(ynab: YNABClient, plan_id: str, account_id: UUID, transactions: list[ImportedTransaction]) -> ImportResult:
    if not transactions:
        return ImportResult(added=0, duplicates=0)
    return ynab.create_transactions(
        plan_id,
        [
            NewTransaction(
                account_id=account_id,
                date=txn.date,
                amount=txn.amount,
                payee_name=txn.payee,
                import_id=txn.import_id,
                cleared=TransactionClearedStatus.CLEARED,
            )
            for txn in transactions
        ],
    )


def _delete(
    ynab: YNABClient,
    plan_id: str,
    existing: dict[str, ExistingTransaction],
    transactions: list[ImportedTransaction],
) -> int:
    """Delete transactions from YNAB, except where that would upset something else there. Returns how many."""
    deleted = 0
    for txn in transactions:
        found = existing.get(txn.import_id)
        if found and found.locked:
            click.echo(
                f"The bank no longer lists {_describe(txn)}. It was kept in YNAB "
                "because it is reconciled or a transfer. Please check it."
            )
            continue
        if found:  # Otherwise the user has deleted it
            ynab.delete_transaction(plan_id, found.id)
            deleted += 1
        txn.remove()
    return deleted
