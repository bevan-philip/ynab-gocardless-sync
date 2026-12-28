"""The user's settings, credentials and sync state, kept in one YAML file."""

import os
import tempfile
from datetime import date, timedelta
from pathlib import Path
from typing import Any

import yaml

from .errors import SyncError

CONFIG_DIR = Path.home() / ".ynab_sync"
CONFIG_FILE = CONFIG_DIR / "config.yaml"


def ensure_config_dir() -> None:
    """Ensure the configuration directory exists and only the user can enter it."""
    CONFIG_DIR.mkdir(parents=True, exist_ok=True)
    CONFIG_DIR.chmod(0o700)


def load_config() -> dict[str, Any]:
    """Load the configuration, filling in whatever is missing."""
    try:
        config = yaml.safe_load(CONFIG_FILE.read_text())
    except FileNotFoundError:
        config = None
    except yaml.YAMLError as e:
        # Not the parser's message: it quotes the file, which holds credentials
        raise SyncError(f"{CONFIG_FILE} is not valid YAML. Fix it, or delete it to start again.") from e

    config = config or {}
    for section in ("ynab", "gocardless"):
        config[section] = config.get(section) or {}
    # last_sync was a single date for all accounts. Where it had got to is where
    # syncing now starts.
    if "last_sync" in config:
        config.setdefault("sync_start_date", str(config.pop("last_sync"))[:10])
    default_start = date.today() - timedelta(days=7)
    config["sync_start_date"] = _iso_date(config.get("sync_start_date") or default_start)
    last_syncs = config.get("account_last_sync") or {}
    config["account_last_sync"] = {account: _iso_date(day) for account, day in last_syncs.items() if day}
    return config


def _iso_date(value: object) -> str:
    # Without quotes, which are easily left out by hand, YAML reads it as a date
    try:
        return date.fromisoformat(str(value)[:10]).isoformat()
    except ValueError:
        raise SyncError(f"{CONFIG_FILE} has a date that is not like 2023-01-01: {value!r}") from None


def save_config(config: dict[str, Any]) -> None:
    """Replace the configuration file in one step, readable only by the user."""
    ensure_config_dir()
    target = CONFIG_FILE.resolve()  # Keep a symlinked config a symlink
    fd, temporary = tempfile.mkstemp(dir=target.parent, prefix=".config-")  # Created with mode 0600
    try:
        with os.fdopen(fd, "w") as f:
            yaml.safe_dump(config, f)
            f.flush()
            os.fsync(f.fileno())
        Path(temporary).replace(target)
    except BaseException:
        Path(temporary).unlink()
        raise
