"""The user's settings, credentials and sync state, kept in one YAML file."""

import os
import tempfile
from dataclasses import asdict, dataclass, field, fields
from datetime import date, timedelta
from pathlib import Path

import yaml

from .errors import SyncError

CONFIG_DIR = Path.home() / ".ynab_sync"
CONFIG_FILE = CONFIG_DIR / "config.yaml"


@dataclass
class YNABConfig:
    api_key: str | None = field(default=None, repr=False)
    budget_id: str | None = None

    def credentials(self) -> tuple[str, str]:
        """Get the API key and budget ID, or raise SyncError."""
        if not self.api_key or not self.budget_id:
            raise SyncError("YNAB API key or budget ID not found. Please run 'ynab-sync configure' first.")
        return self.api_key, self.budget_id


@dataclass
class GoCardlessConfig:
    secret_id: str | None = field(default=None, repr=False)
    secret_key: str | None = field(default=None, repr=False)
    institution_id: str | None = None
    requisition_id: str | None = None  # The bank connection
    mapped_requisition_id: str | None = None  # The one that account_mappings is for; older versions did not save it

    def credentials(self) -> tuple[str, str]:
        """Get the secret ID and secret key, or raise SyncError."""
        if not self.secret_id or not self.secret_key:
            raise SyncError("GoCardless credentials not found. Please run 'ynab-sync configure' first.")
        return self.secret_id, self.secret_key

    def connection(self) -> str:
        """Get the ID of the bank connection, or raise SyncError."""
        if not self.requisition_id:
            raise SyncError("No bank connection found. Please run 'ynab-sync add-connection' first.")
        return self.requisition_id


@dataclass
class Config:
    """Settings that are missing are None, until the command that asks for them has run."""

    sync_start_date: date
    ynab: YNABConfig = field(default_factory=YNABConfig)
    gocardless: GoCardlessConfig = field(default_factory=GoCardlessConfig)
    account_mappings: dict[str, str] = field(default_factory=dict)  # Bank account to YNAB account
    account_last_sync: dict[str, date] = field(default_factory=dict)  # By YNAB account

    def current_mappings(self) -> dict[str, str]:
        """Get the account mappings, or raise SyncError if they are not for the current bank connection."""
        connection = self.gocardless.connection()
        if not self.account_mappings:
            raise SyncError("No account mappings found. Please run 'ynab-sync map-accounts' first.")
        mapped_for = self.gocardless.mapped_requisition_id
        if mapped_for and mapped_for != connection:  # If it was not saved, there is no telling
            raise SyncError(
                "Your account mappings are for an earlier bank connection. "
                "Please run 'ynab-sync map-accounts' to map the accounts of the new one."
            )
        return self.account_mappings


def ensure_config_dir() -> None:
    """Ensure the configuration directory exists and only the user can enter it."""
    CONFIG_DIR.mkdir(parents=True, exist_ok=True)
    CONFIG_DIR.chmod(0o700)


def load_config() -> Config:
    """Load the configuration, filling in whatever is missing."""
    try:
        content = yaml.safe_load(CONFIG_FILE.read_text())
    except FileNotFoundError:
        content = None
    except yaml.YAMLError as e:
        # Not the parser's message: it quotes the file, which holds credentials
        raise SyncError(f"{CONFIG_FILE} is not valid YAML. Fix it, or delete it to start again.") from e

    content = _section(content, "settings")
    ynab = _texts(content.get("ynab"), "ynab")
    gocardless = _texts(content.get("gocardless"), "gocardless")
    # last_sync was a single date for all accounts. Where it had got to is where
    # syncing now starts.
    start = content.get("sync_start_date") or content.get("last_sync")
    last_syncs = _section(content.get("account_last_sync"), "account_last_sync")
    return Config(
        ynab=YNABConfig(**{key: ynab.get(key) for key in _names(YNABConfig)}),
        gocardless=GoCardlessConfig(**{key: gocardless.get(key) for key in _names(GoCardlessConfig)}),
        sync_start_date=_date(start) if start else date.today() - timedelta(days=7),
        account_mappings=_texts(content.get("account_mappings"), "account_mappings"),
        account_last_sync={account: _date(day) for account, day in last_syncs.items() if day},
    )


def _names(section: type[YNABConfig | GoCardlessConfig]) -> list[str]:
    return [setting.name for setting in fields(section)]


def _section(value: object, name: str) -> dict[str, object]:
    if value is None:
        return {}
    if not isinstance(value, dict):
        raise SyncError(f"{CONFIG_FILE} has something other than a list of names and values for {name}")
    return {str(key): item for key, item in value.items()}


def _texts(value: object, name: str) -> dict[str, str]:
    """Read a section that holds only text, leaving out what is empty."""
    texts = {}
    for key, item in _section(value, name).items():
        if item is None:
            continue
        if not isinstance(item, str):
            # Not converted: YAML has already changed some, such as 0123 to 83. Nor shown, as it may be a credential.
            raise SyncError(f"{CONFIG_FILE} has a value for {key} in {name} that is not text. Put it in quotes.")
        texts[key] = item
    return texts


def _date(value: object) -> date:
    # Without quotes, which are easily left out by hand, YAML reads it as a date
    try:
        return date.fromisoformat(str(value)[:10])
    except ValueError:
        raise SyncError(f"{CONFIG_FILE} has a date that is not like 2023-01-01: {value!r}") from None


def save_config(config: Config) -> None:
    """Replace the configuration file in one step, readable only by the user."""
    content = {
        "ynab": _without_missing(config.ynab),
        "gocardless": _without_missing(config.gocardless),
        "sync_start_date": config.sync_start_date.isoformat(),
        "account_mappings": config.account_mappings,
        "account_last_sync": {account: day.isoformat() for account, day in config.account_last_sync.items()},
    }
    ensure_config_dir()
    target = CONFIG_FILE.resolve()  # Keep a symlinked config a symlink
    fd, temporary = tempfile.mkstemp(dir=target.parent, prefix=".config-")  # Created with mode 0600
    try:
        with os.fdopen(fd, "w") as f:
            yaml.safe_dump(content, f)
            f.flush()
            os.fsync(f.fileno())
        Path(temporary).replace(target)
    except BaseException:
        Path(temporary).unlink()
        raise


def _without_missing(section: YNABConfig | GoCardlessConfig) -> dict[str, str]:
    return {key: value for key, value in asdict(section).items() if value is not None}
