from datetime import date, timedelta

import pytest
import tomlkit

from ynab_sync.config import Config, GoCardlessConfig, YNABConfig, load_config, save_config
from ynab_sync.errors import SyncError

CONFIG = Config(sync_start_date=date(2026, 1, 1), ynab=YNABConfig(api_key="secret"))


def test_saved_config_is_private_even_if_it_was_not_before(config_file):
    config_file.parent.mkdir(mode=0o755)
    config_file.write_text("")
    config_file.chmod(0o644)

    save_config(CONFIG)

    assert config_file.stat().st_mode & 0o777 == 0o600
    assert config_file.parent.stat().st_mode & 0o777 == 0o700


def test_failed_save_keeps_the_old_config(config_file, monkeypatch):
    save_config(CONFIG)

    def fail(content, f):
        f.write("half")
        raise OSError("disk full")

    monkeypatch.setattr(tomlkit, "dump", fail)
    with pytest.raises(OSError, match="disk full"):
        save_config(Config(sync_start_date=date(2026, 2, 1)))

    assert load_config() == CONFIG
    assert list(config_file.parent.iterdir()) == [config_file]


@pytest.mark.parametrize("content", [None, "", "[ynab]"])
def test_missing_parts_are_filled_in(config_file, content):
    if content is not None:
        config_file.parent.mkdir()
        config_file.write_text(content)

    config = load_config()

    assert config == Config(sync_start_date=date.today() - timedelta(days=7))


def test_invalid_config_is_reported_without_quoting_it(config_file):
    config_file.parent.mkdir()
    config_file.write_text("api_key = 'secret\n")

    with pytest.raises(SyncError, match="not valid TOML") as error:
        load_config()

    assert "secret" not in error.value.message


@pytest.mark.parametrize("written", ["2025-03-09", "'2025-03-09'", "2025-03-09 12:30:00"])
def test_dates_may_have_quotes(config_file, written):
    config_file.parent.mkdir()
    config_file.write_text(f"sync_start_date = {written}\n")

    assert load_config().sync_start_date == date(2025, 3, 9)


@pytest.mark.parametrize("content", ["sync_start_date = 'soon'", "sync_start_date = 9"])
def test_invalid_dates_are_reported(config_file, content):
    config_file.parent.mkdir()
    config_file.write_text(content)

    with pytest.raises(SyncError, match="not like 2023-01-01"):
        load_config()


@pytest.mark.parametrize(
    ("content", "problem"),
    [
        ("ynab = 'secret'", "for ynab"),
        ("account_mappings = ['secret']", "for account_mappings"),
        ("ynab = {api_key = 83}", "api_key in ynab that is not text"),
        ("account_mappings = {account = ['secret']}", "account in account_mappings that is not text"),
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
    )

    save_config(config)

    assert load_config() == config


def test_saving_keeps_comments_but_not_what_was_removed(config_file):
    config_file.parent.mkdir()
    config_file.write_text("""\
# My settings
[ynab]
api_key = "old"  # Expires in May
old_setting = "x"

[account_mappings]
# Joint account
one = "a"
two = "b"
""")
    config = load_config()
    config.ynab.api_key = "new"
    config.account_mappings = {"one": "c"}

    save_config(config)

    text = config_file.read_text()
    assert load_config() == config
    assert 'api_key = "new"  # Expires in May' in text and "# My settings" in text and "# Joint account" in text
    assert "old_setting" not in text and "two" not in text
