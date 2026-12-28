from datetime import date, timedelta

import pytest
import yaml

from ynab_sync.config import Config, GoCardlessConfig, YNABConfig, load_config, save_config
from ynab_sync.errors import SyncError

CONFIG = Config(sync_start_date=date(2026, 1, 1), ynab=YNABConfig(api_key="secret"))


def test_saved_config_is_private_even_if_it_was_not_before(config_file):
    config_file.parent.mkdir(mode=0o755)
    config_file.write_text("{}")
    config_file.chmod(0o644)

    save_config(CONFIG)

    assert config_file.stat().st_mode & 0o777 == 0o600
    assert config_file.parent.stat().st_mode & 0o777 == 0o700


def test_failed_save_keeps_the_old_config(config_file, monkeypatch):
    save_config(CONFIG)

    def fail(content, f):
        f.write("half")
        raise OSError("disk full")

    monkeypatch.setattr(yaml, "safe_dump", fail)
    with pytest.raises(OSError, match="disk full"):
        save_config(Config(sync_start_date=date(2026, 2, 1)))

    assert load_config() == CONFIG
    assert list(config_file.parent.iterdir()) == [config_file]


@pytest.mark.parametrize("content", [None, "", "ynab:\nsync_start_date:\n"])
def test_missing_parts_are_filled_in(config_file, content):
    if content is not None:
        config_file.parent.mkdir()
        config_file.write_text(content)

    config = load_config()

    assert config == Config(sync_start_date=date.today() - timedelta(days=7))


def test_invalid_config_is_reported_without_quoting_it(config_file):
    config_file.parent.mkdir()
    config_file.write_text("api_key: 'secret\n")

    with pytest.raises(SyncError, match="not valid YAML") as error:
        load_config()

    assert "secret" not in error.value.message


@pytest.mark.parametrize("written", ["2025-03-09", "'2025-03-09'", "2025-03-09 12:30:00"])
def test_dates_need_no_quotes(config_file, written):
    config_file.parent.mkdir()
    config_file.write_text(f"sync_start_date: {written}\naccount_last_sync:\n  account: {written}\n  other:\n")

    config = load_config()

    assert config.sync_start_date == date(2025, 3, 9)
    assert config.account_last_sync == {"account": date(2025, 3, 9)}


@pytest.mark.parametrize("content", ["sync_start_date: soon", "account_last_sync: {account: 9}"])
def test_invalid_dates_are_reported(config_file, content):
    config_file.parent.mkdir()
    config_file.write_text(content)

    with pytest.raises(SyncError, match="not like 2023-01-01"):
        load_config()


@pytest.mark.parametrize(
    ("content", "problem"),
    [
        ("secret", "for settings"),
        ("ynab: secret", "for ynab"),
        ("account_mappings: [secret]", "for account_mappings"),
        ("ynab: {api_key: 0123}", "api_key in ynab that is not text"),
        ("account_mappings: {account: [secret]}", "account in account_mappings that is not text"),
    ],
)
def test_settings_of_the_wrong_kind_are_reported_without_quoting_them(config_file, content, problem):
    config_file.parent.mkdir()
    config_file.write_text(content)

    with pytest.raises(SyncError, match=problem) as error:
        load_config()

    assert "secret" not in error.value.message and "83" not in error.value.message


def test_everything_that_is_saved_is_loaded_again(config_file):
    config = Config(
        sync_start_date=date(2026, 1, 1),
        ynab=YNABConfig(api_key="key", budget_id="plan"),
        gocardless=GoCardlessConfig("id", "key", "bank", "new", "old"),
        account_mappings={"bank account": "ynab account"},
        account_last_sync={"ynab account": date(2026, 2, 1)},
    )

    save_config(config)

    assert load_config() == config


def test_last_sync_from_older_versions_becomes_the_start_date(config_file):
    config_file.parent.mkdir()
    config_file.write_text("last_sync: 2025-03-09\n")  # YAML reads this as a date

    assert load_config().sync_start_date == date(2025, 3, 9)
