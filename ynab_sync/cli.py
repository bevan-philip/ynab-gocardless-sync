import logging
from collections.abc import Callable, Collection, Iterator
from datetime import date
from http import HTTPStatus
from typing import Any
from uuid import UUID

import click

from .config import load_config, save_config
from .errors import ApiError, SyncError
from .gocardless import GoCardlessClient
from .gocardless_api.models import DetailSchema, StatusEnum
from .gocardless_api.types import Unset
from .logging_config import configure_logging
from .sync import UNMAPPED, sync_transactions

NEVER_COMPLETED = "was never completed"


@click.group()
@click.option("--verbose", "-v", count=True, help="Increase verbosity (can be used multiple times)")
def cli(verbose: int) -> None:
    """YNAB Bank Sync Tool - Sync transactions from your bank to YNAB.

    Usage flow:
    1. ynab-sync configure - Set up API keys
    2. ynab-sync add-connection - Connect to GoCardless and your bank
    3. ynab-sync map-accounts - Map bank accounts to YNAB accounts
    4. ynab-sync sync - Sync transactions from your bank to YNAB
    """
    configure_logging({0: logging.WARNING, 1: logging.INFO}.get(verbose, logging.DEBUG))


@cli.command()
@click.option("--country", default="gb", help="Two-letter country code (e.g. gb, us)")
@click.option("--name", help="Filter institutions by name (case-insensitive partial match)")
def list_institutions(country: str, name: str | None) -> None:
    """List available banking institutions."""
    with _gocardless_client(load_config()) as client:
        institutions = client.get_institutions(country)
    if name:
        institutions = [inst for inst in institutions if name.lower() in inst.name.lower()]

    scope = country.upper() + (f" matching '{name}'" if name else "")
    if not institutions:
        click.echo(f"\nNo institutions found for {scope}")
        return

    click.echo(f"\nAvailable institutions for {scope}:")
    click.echo("-" * 80)
    for inst in institutions:
        click.echo(f"ID: {inst.id}")
        click.echo(f"Name: {inst.name}")
        click.echo(f"BIC: {inst.bic or 'Unknown'}")
        click.echo(f"Transaction History: {inst.transaction_total_days or 'Unknown'} days")
        click.echo("-" * 80)


@cli.command()
def configure() -> None:
    """Configure API keys and settings."""
    config = load_config()
    ynab, gocardless = config["ynab"], config["gocardless"]

    click.echo("\n=== YNAB Configuration ===")
    ynab["api_key"] = _prompt_secret("YNAB API Key", ynab.get("api_key"))
    ynab["budget_id"] = click.prompt(
        "YNAB Budget ID (the first ID in the URL when viewing your budget)",
        default=ynab.get("budget_id") or None,
    )

    click.echo("\n=== GoCardless Configuration ===")
    gocardless["secret_id"] = _prompt_secret("GoCardless Secret ID", gocardless.get("secret_id"))
    gocardless["secret_key"] = _prompt_secret("GoCardless Secret Key", gocardless.get("secret_key"))

    click.echo("\n=== Sync Configuration ===")
    start_date = click.prompt(
        "Import transactions from (YYYY-MM-DD)",
        default=config["sync_start_date"],
        value_proc=_parse_date,
    )
    if start_date != config["sync_start_date"]:
        config["sync_start_date"] = start_date
        config["account_last_sync"] = {}  # Start again from the new date

    save_config(config)
    click.echo("\nConfiguration saved successfully!")


def _prompt_secret(label: str, current: str | None) -> str:
    """Prompt without showing the current value or what is typed."""
    if current:
        label += " (press Enter to keep the current one)"
    return click.prompt(label, default=current or None, hide_input=True, show_default=False)


def _parse_date(value: str) -> str:
    try:
        return date.fromisoformat(value).isoformat()
    except ValueError:
        raise click.BadParameter(f"{value!r} is not a date like 2023-01-01") from None


@cli.command()
def add_connection() -> None:
    """Connect to GoCardless and authenticate with your bank."""
    config = load_config()
    with _gocardless_client(config) as client:
        if _has_live_connection(client, config) and not click.confirm(
            "You already have a bank connection. Do you want to create a new one?", default=False
        ):
            click.echo("Using existing bank connection.")
            click.echo("You can run 'ynab-sync map-accounts' to update your account mappings.")
            return

        country = click.prompt("Enter country code (e.g. gb, us)", default="gb")
        institutions = client.get_institutions(country)
        if not institutions:
            raise SyncError(f"No institutions found for {country.upper()}")

        click.echo("\n=== Available Institutions ===")
        for i, inst in enumerate(institutions, 1):
            click.echo(f"{i}. {inst.name} ({inst.id})")
        selection = click.prompt(
            "Select an institution by number", type=click.IntRange(1, len(institutions)), default=1
        )
        institution = institutions[selection - 1]
        click.echo(f"Selected: {institution.name}")

        requisition = client.create_requisition("https://localhost", institution.id)

    # Only now is there something to replace the old connection with. The
    # mappings stay until map-accounts knows which accounts the new one covers,
    # but sync refuses to use them for it.
    if config.get("account_mappings") and (old := config["gocardless"].get("requisition_id")):
        config["gocardless"].setdefault("mapped_requisition_id", old)  # Older versions did not save it
    config["gocardless"]["institution_id"] = institution.id
    config["gocardless"]["requisition_id"] = str(requisition.id)
    save_config(config)

    click.echo(f"\nPlease complete authentication by visiting: {requisition.link}")
    click.echo("After authentication, run 'ynab-sync map-accounts' to map your accounts.")


def _gocardless_client(config: dict[str, Any]) -> GoCardlessClient:
    secret_id = config["gocardless"].get("secret_id")
    secret_key = config["gocardless"].get("secret_key")
    if not secret_id or not secret_key:
        raise SyncError("GoCardless credentials not found. Please run 'ynab-sync configure' first.")
    return GoCardlessClient(secret_id, secret_key)


def _has_live_connection(client: GoCardlessClient, config: dict[str, Any]) -> bool:
    requisition_id = config["gocardless"].get("requisition_id")
    if not requisition_id:
        return False
    try:
        problem = _link_problem(client.get_requisition(requisition_id).status)
    except ApiError as e:
        if e.status != HTTPStatus.NOT_FOUND:
            raise  # A passing failure says nothing about the connection
        problem = "no longer exists"
    if problem:
        click.echo(f"Your existing bank connection {problem}. Creating a new one.")
    return not problem


def _link_problem(status: StatusEnum | Unset) -> str | None:
    """Why a bank connection cannot be used, or None if it can."""
    match status:
        case StatusEnum.LN:
            return None
        case StatusEnum.EX:
            return "has expired"
        case StatusEnum.RJ:
            return "was rejected"
        case StatusEnum.SU:
            return "was suspended"
        case _:  # The steps of linking a bank
            return NEVER_COMPLETED


def _check_mappings_are_current(config: dict[str, Any]) -> None:
    """Raise SyncError if the accounts were mapped for an earlier connection than the current one."""
    mapped_for = config["gocardless"].get("mapped_requisition_id")
    # Older versions did not save it, and then there is no telling
    if mapped_for and mapped_for != config["gocardless"]["requisition_id"]:
        raise SyncError(
            "Your account mappings are for an earlier bank connection. "
            "Please run 'ynab-sync map-accounts' to map the accounts of the new one."
        )


@cli.command()
def map_accounts() -> None:
    """Configure mappings between bank accounts and YNAB accounts."""
    config = load_config()
    requisition_id = config["gocardless"].get("requisition_id")
    if not requisition_id:
        raise SyncError("No bank connection found. Please run 'ynab-sync add-connection' first.")

    old_mappings = config.get("account_mappings") or {}
    mappings = {}  # Only the accounts of the current connection
    with _gocardless_client(config) as client:
        requisition = client.get_requisition(requisition_id)
        problem = _link_problem(requisition.status)
        if problem == NEVER_COMPLETED:
            raise SyncError(
                f"Your bank connection {problem}. Please complete authentication by visiting "
                f"{requisition.link}, or run 'ynab-sync add-connection' to start again."
            )
        if problem:
            raise SyncError(f"Your bank connection {problem}. Please run 'ynab-sync add-connection' to renew it.")
        if not requisition.accounts:
            raise SyncError(
                "Your bank connection has no accounts. Please run 'ynab-sync add-connection' to start again."
            )

        click.echo("\n=== Account Mapping Configuration ===")
        for account_id in map(str, requisition.accounts):
            click.echo("\nBank Account:")
            for label, value in _describe_account(client, account_id):
                click.echo(f"  {label}: {value}")
            mappings[account_id] = click.prompt(
                "Enter YNAB Account ID for this bank account (use unmapped if you want to ignore this account)",
                default=old_mappings.get(account_id, UNMAPPED),
                value_proc=lambda value: _parse_mapping(value, taken=mappings.values()),
            )

    config["account_mappings"] = mappings
    config["gocardless"]["mapped_requisition_id"] = requisition_id
    save_config(config)
    click.echo("\nAccount mappings saved successfully!")
    click.echo("You can now run 'ynab-sync sync' to sync transactions.")


def _describe_account(client: GoCardlessClient, account_id: str) -> Iterator[tuple[str, str]]:
    """What helps the user to recognise an account, as (label, value) pairs."""
    account = client.get_account(account_id)
    # Banks allow only a few of these requests a day, and mapping works without
    details = _optional(client.get_account_details, account_id) or DetailSchema()
    balances = _optional(client.get_account_balances, account_id) or []

    name = details.display_name or details.name or account.name or details.owner_name or account.owner_name
    yield "Name", name or "Unknown Account"
    yield "Account Number", account.iban or details.scan or account.bban or "Unknown"
    yield "Currency", details.currency or "Unknown"
    yield "Status", account.status or "Unknown"
    if balances:
        latest = max(balances, key=lambda b: b.reference_date or "").balance_amount
        yield "Balance", f"{latest.amount} {latest.currency}"


def _optional[T](request: Callable[[str], T], account_id: str) -> T | None:
    try:
        return request(account_id)
    except ApiError:
        return None


def _parse_mapping(value: str, taken: Collection[str]) -> str:
    if value.lower() == UNMAPPED:
        return UNMAPPED
    try:
        value = str(UUID(value))
    except ValueError:
        raise click.BadParameter("A YNAB Account ID looks like 01234567-89ab-cdef-0123-456789abcdef") from None
    if value in taken:
        raise click.BadParameter("Another bank account is already mapped to that YNAB account")
    return value


@cli.command()
def sync() -> None:
    """Sync transactions from your bank to YNAB."""
    config = load_config()
    if not config["ynab"].get("api_key") or not config["ynab"].get("budget_id"):
        raise SyncError("YNAB API key or budget ID not found. Please run 'ynab-sync configure' first.")
    if not config["gocardless"].get("secret_id") or not config["gocardless"].get("secret_key"):
        raise SyncError("GoCardless credentials not found. Please run 'ynab-sync configure' first.")
    if not config["gocardless"].get("requisition_id"):
        raise SyncError("No bank connection found. Please run 'ynab-sync add-connection' first.")
    if not config.get("account_mappings"):
        raise SyncError("No account mappings found. Please run 'ynab-sync map-accounts' first.")

    _check_mappings_are_current(config)

    result = sync_transactions(config)
    click.echo(f"Added {result.added} transactions to YNAB ({result.duplicates} were already there).")
    if result.updated:
        click.echo(f"Updated {result.updated} transactions that the bank changed.")
    if result.deleted:
        click.echo(f"Deleted {result.deleted} transactions that the bank no longer lists.")
    if result.failures:
        raise SyncError("Some accounts were not synced:\n" + "\n".join(result.failures))


if __name__ == "__main__":
    cli()
