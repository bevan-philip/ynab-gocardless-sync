"""Copies transactions from each mapped bank account into YNAB."""

from datetime import date
from typing import Dict
from uuid import UUID

import click

from .config import load_config, update_last_sync
from .gocardless import GoCardlessClient
from .transactions import prepare_ynab_transactions
from .ynab import YNABClient

def sync_transactions() -> Dict[str, int]:
    """Sync transactions from GoCardless to YNAB."""
    config = load_config()
    
    # Initialize API clients
    ynab_client = YNABClient(config["ynab"]["api_key"])
    gocardless_client = GoCardlessClient(
        secret_id=config["gocardless"]["secret_id"],
        secret_key=config["gocardless"]["secret_key"]
    )
    
    # Get last sync time
    last_sync = config["last_sync"]  # Already in YYYY-MM-DD format
    
    # Get account mappings
    account_mappings = config.get("account_mappings", {})
    
    # Fetch and process transactions for each mapped account
    total_added = 0
    for bank_account_id, ynab_account_id in account_mappings.items():
        if ynab_account_id == "unmapped":
            continue

        click.echo(f"Fetching transactions for account {bank_account_id} since {last_sync}")
        
        transactions = gocardless_client.get_booked_transactions(
            bank_account_id,
            date_from=date.fromisoformat(last_sync)
        )
        
        if not transactions:
            continue
            
        click.echo(f"Fetched transactions since {last_sync} for account {bank_account_id}")
        
        ynab_transactions = prepare_ynab_transactions(
            transactions,
            UUID(ynab_account_id)
        )

        if not ynab_transactions:
            continue
            
        result = ynab_client.create_transactions(
            config["ynab"]["budget_id"],
            ynab_transactions
        )

        total_added += result.added
    
    # Update last sync time on success
    update_last_sync()
    
    return {
        "added": total_added
    }
