import click
import logging
from datetime import date
from typing import Optional, Dict, Any

from .logging_config import configure_logging
from .config import load_config, save_config
from .sync import sync_transactions
from .errors import ApiError, SyncError
from .gocardless import GoCardlessClient
from .gocardless_api.models import StatusEnum

@click.group()
@click.option('--verbose', '-v', count=True, help='Increase verbosity (can be used multiple times)')
def cli(verbose):
    """YNAB Bank Sync Tool - Sync transactions from your bank to YNAB.
    
    Usage flow:
    1. ynab-sync configure - Set up API keys
    2. ynab-sync add-connection - Connect to GoCardless and your bank
    3. ynab-sync map-accounts - Map bank accounts to YNAB accounts
    4. ynab-sync sync - Sync transactions from your bank to YNAB
    """
    # Configure logging based on verbosity
    if verbose == 0:
        configure_logging(logging.WARNING)
    elif verbose == 1:
        configure_logging(logging.INFO)
    else:
        configure_logging(logging.DEBUG)
    pass

@cli.command()
@click.option('--country', default='gb', help='Two-letter country code (e.g. gb, us)')
@click.option('--name', help='Filter institutions by name (case-insensitive partial match)')
def list_institutions(country, name):
    """List available banking institutions."""
    config = load_config()
    if not config.get("gocardless", {}).get("secret_id"):
        click.echo("Please configure GoCardless credentials first using 'ynab-sync configure'")
        return

    client = GoCardlessClient(
        secret_id=config["gocardless"]["secret_id"],
        secret_key=config["gocardless"]["secret_key"]
    )
    
    try:
        institutions = client.get_institutions(country)
        if name:
            institutions = [
                inst for inst in institutions 
                if name.lower() in inst.name.lower()
            ]
            
        if not institutions:
            click.echo(f"\nNo institutions found for {country.upper()}" + 
                      (f" matching '{name}'" if name else ""))
            return

        click.echo(f"\nAvailable institutions for {country.upper()}" + 
                  (f" matching '{name}'" if name else "") + ":")
        click.echo("-" * 80)
        for inst in institutions:
            click.echo(f"ID: {inst.id}")
            click.echo(f"Name: {inst.name}")
            click.echo(f"BIC: {inst.bic or 'Unknown'}")
            click.echo(f"Transaction History: {inst.transaction_total_days} days")
            click.echo("-" * 80)
    except SyncError:
        raise
    except Exception as e:
        click.echo(f"Error fetching institutions: {str(e)}", err=True)
        raise click.Abort()

@cli.command()
def configure():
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

def _prompt_secret(label, current):
    """Prompt without showing the current value or what is typed."""
    if current:
        label += " (press Enter to keep the current one)"
    return click.prompt(label, default=current or None, hide_input=True, show_default=False)

def _parse_date(value):
    try:
        return date.fromisoformat(value).isoformat()
    except ValueError:
        raise click.BadParameter(f"{value!r} is not a date like 2023-01-01")

@cli.command()
def add_connection():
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
    # mappings stay until map-accounts knows which accounts the new one covers.
    config["gocardless"]["institution_id"] = institution.id
    config["gocardless"]["requisition_id"] = str(requisition.id)
    save_config(config)

    click.echo(f"\nPlease complete authentication by visiting: {requisition.link}")
    click.echo("After authentication, run 'ynab-sync map-accounts' to map your accounts.")

def _gocardless_client(config):
    secret_id = config["gocardless"].get("secret_id")
    secret_key = config["gocardless"].get("secret_key")
    if not secret_id or not secret_key:
        raise SyncError("GoCardless credentials not found. Please run 'ynab-sync configure' first.")
    return GoCardlessClient(secret_id, secret_key)

def _has_live_connection(client, config):
    requisition_id = config["gocardless"].get("requisition_id")
    if not requisition_id:
        return False
    try:
        if client.get_requisition(requisition_id).status == StatusEnum.LN:
            return True
    except ApiError as e:
        if e.status != 404:
            raise  # A passing failure says nothing about the connection
    click.echo("Your existing bank connection has expired or was never completed. Creating a new one.")
    return False

@cli.command()
def map_accounts():
    """Configure mappings between bank accounts and YNAB accounts."""
    config = load_config()
    if not config.get("gocardless", {}).get("requisition_id"):
        click.echo("No bank connection found. Please run 'ynab-sync add-connection' first.")
        return

    client = GoCardlessClient(
        secret_id=config["gocardless"]["secret_id"],
        secret_key=config["gocardless"]["secret_key"]
    )
    
    try:
        # Get bank accounts
        requisition = client.get_requisition(config["gocardless"]["requisition_id"])
        if not requisition.accounts:
            click.echo("No bank accounts found. Please complete authentication first by running 'ynab-sync add-connection'.")
            return

        # Get account details
        bank_accounts = []
        for account_id in map(str, requisition.accounts):
            account_details = client.get_account(account_id)
            balances = client.get_account_balances(account_id)
            
            # Get the most recent balance
            current_balance = None
            if balances:
                # Sort by reference date and get the most recent
                latest_balance = sorted(
                    balances,
                    key=lambda x: x.reference_date or "",
                    reverse=True
                )[0]
                current_balance = latest_balance.balance_amount
            
            bank_accounts.append({
                "id": account_id,
                "name": account_details.owner_name or "Unknown Account",
                "iban": account_details.iban or "No IBAN",
                "currency": "Unknown",
                "status": account_details.status or "Unknown",
                "balance": current_balance
            })

        # Initialize or get existing mappings
        account_mappings = config.get("account_mappings", {})
        
        click.echo("\n=== Account Mapping Configuration ===")
        for bank_account in bank_accounts:
            click.echo(f"\nBank Account:")
            click.echo(f"  Name: {bank_account['name']}")
            click.echo(f"  IBAN: {bank_account['iban']}")
            click.echo(f"  Currency: {bank_account['currency']}")
            click.echo(f"  Status: {bank_account['status']}")
            if bank_account['balance']:
                click.echo(f"  Balance: {bank_account['balance'].amount} {bank_account['balance'].currency}")
            ynab_account_id = click.prompt(
                "Enter YNAB Account ID for this bank account (use unmapped if you want to ignore this account)",
                type=str,
                default="unmapped"
            )
            if ynab_account_id:
                account_mappings[bank_account["id"]] = ynab_account_id

        config["account_mappings"] = account_mappings
        
        # Mark accounts as validated since we just mapped them
        config["accounts_validated"] = True
        
        save_config(config)
        click.echo("\nAccount mappings saved successfully!")
        click.echo("You can now run 'ynab-sync sync' to sync transactions.")

    except SyncError:
        raise
    except Exception as e:
        click.echo(f"Error configuring account mappings: {str(e)}", err=True)
        raise click.Abort()

@cli.command()
def sync():
    """Sync transactions from your bank to YNAB."""
    config = load_config()
    
    # Check if we have the necessary configuration
    if not config.get("ynab", {}).get("api_key"):
        click.echo("YNAB API key not found. Please run 'ynab-sync configure' first.")
        return
        
    if not config.get("gocardless", {}).get("requisition_id"):
        click.echo("No bank connection found. Please run 'ynab-sync add-connection' first.")
        return
        
    if not config.get("account_mappings"):
        click.echo("No account mappings found. Please run 'ynab-sync map-accounts' first.")
        return
    
    result = sync_transactions(config)
    click.echo(f"Added {result.added} transactions to YNAB ({result.duplicates} were already there).")
    if result.failures:
        raise SyncError("Some accounts were not synced:\n" + "\n".join(result.failures))

if __name__ == "__main__":
    cli() 