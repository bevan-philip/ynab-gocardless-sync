import os
import yaml
from datetime import datetime, timedelta, UTC
from pathlib import Path

CONFIG_DIR = Path.home() / ".ynab_sync"
CONFIG_FILE = CONFIG_DIR / "config.yaml"

def ensure_config_dir():
    """Ensure the configuration directory exists."""
    CONFIG_DIR.mkdir(parents=True, exist_ok=True)

def load_config():
    """Load configuration from file."""
    ensure_config_dir()
    
    if not CONFIG_FILE.exists():
        return {
            "last_sync": (datetime.now(UTC) - timedelta(days=7)).date().isoformat(),
            "ynab": {
                "budget_id": None,
                "account_id": None,
            }
        }
    
    with open(CONFIG_FILE) as f:
        config = yaml.safe_load(f)

    return config

def save_config(config):
    """Save configuration to file."""
    ensure_config_dir()
    
    with open(CONFIG_FILE, "w") as f:
        yaml.safe_dump(config, f)

def update_last_sync():
    """Update the last sync time in the configuration."""
    config = load_config()
    config["last_sync"] = datetime.now(UTC).date().isoformat()
    save_config(config) 