# YNAB Bank Sync Tool

A command-line tool to sync bank transactions from Chase (via GoCardless) to YNAB (You Need a Budget).

> [!IMPORTANT]
> GoCardless no longer accepts new signups for its Bank Account Data API. You can only use this tool if you already have an account with API access.

## Installation

1. Clone this repository
2. Install dependencies:

```bash
uv sync
```

Run commands with `uv run`, as below, or activate the virtual environment and leave it out. To see them all:

```bash
uv run ynab-sync --help
```

## Configuration

You'll need:
- YNAB API Key (from YNAB settings)
- YNAB Budget ID (the first ID in the URL when viewing your budget in the browser)
- GoCardless Secret ID
- GoCardless Secret Key

Set up your credentials, and the date to import transactions from:

```bash
uv run ynab-sync configure
```

Connect to your bank through GoCardless:

```bash
uv run ynab-sync add-connection
```

Once you have completed the linking process, map your bank accounts to YNAB accounts:

```bash
uv run ynab-sync map-accounts
```

It asks for the YNAB account ID, which is the last ID in the URL when viewing an account in the browser. Each bank account needs its own YNAB account. Enter `unmapped` for accounts you don't want to sync.

## Usage

To sync transactions:

```bash
uv run ynab-sync sync
```

It is safe to run this as often as you like: transactions that are already in YNAB are skipped.

Each sync also looks back 14 days, and corrects YNAB if your bank has added, changed or removed transactions since. See [what happens when my bank changes a transaction](#what-happens-when-my-bank-changes-a-transaction).

It exits with an error if any account could not be synced, so it can be used from a scheduler such as cron.

## Security note
These files are stored unencrypted on disk, readable only by your user:
- `~/.ynab_sync/config.toml` holds your API keys.
- `~/.ynab_sync/transactions.db` holds the transactions that were imported, and when each account was last synced. Keep it: without it, sync starts again from your start date, cannot tell what your bank has changed, and may import some transactions again.

## FAQ
### Can I sync multiple banks?
Not at the moment. You could probably manually swap out the needed entries in the config.toml file to make it work.

### What happens when my bank changes a transaction?
- **It changes the date or amount:** the transaction is updated in YNAB, and keeps its category and memo. YNAB doesn't allow this for split transactions, so those are replaced, and you'll have to split them again.
- **It removes the transaction:** it is deleted from YNAB.
- **The transaction is reconciled or a transfer:** it is left alone, and sync tells you once what the bank changed, or each time while the bank no longer lists it. You'll have to correct it yourself.

If your bank gives a transaction a new ID, or doesn't use IDs and changes its details, it is deleted and imported again, without its category and memo.

Transactions that you delete in YNAB are not imported again.

### Why is a recent transaction missing?
Pending transactions are not imported. They appear once your bank has booked them.

### Using Chase Bank UK
- Chase Bank UK is the one bank this tool has been actually tested on.
- You need to perform the actual linking process on your phone: so send the GoCardless link to your phone, somehow.

### Does this link transactions between accounts?
No, you'll have to manually link those transactions in YNAB. This sadly also means it'll duplicate transactions between accounts on both ends.

(It might be better to only link your current accounts.)

### How often can I do this?
Banks limit how often GoCardless can fetch each account, [to as few as four times a day](https://docs.gocardless.com/docs/bank-account-data). If you reach the limit, the error says how long to wait. See also [how your usage is calculated](https://bankaccountdata.zendesk.com/hc/en-gb/articles/11528933493916-Bank-Account-Data-API-Usage-how-is-your-usage-number-calculated).

### Renewing API access
Access to your bank expires, after 90 days by default, and `sync` will tell you when it has. Run `add-connection` again, and then `map-accounts`. In between, `sync` stops with an error, because it does not know the accounts of the new connection yet.

### Upgrading from a version that used config.yaml
Settings are now in `config.toml`, and the old file is not read. Run `configure`, `add-connection` and `map-accounts` again, and delete `config.yaml`, as it still holds your API keys.

## Development

GitHub Actions runs these checks on pull requests and pushes to `main`:

```bash
uv sync --locked
uv run ruff check
uv run ruff format --check
uv run ty check
uv run pytest
uv build
```

Some tests use [Hypothesis](https://hypothesis.readthedocs.io/en/latest/) to try random examples, so they can find a new failure in code that has not changed. It shows the simplest example it can find, and tries it again on the next run. On GitHub Actions the examples are the same each time.

After a successful push to `main`, download the wheel and source archive from the `ynab-chase-sync` artifact on the workflow run's summary page.

The API clients in `ynab_sync/ynab_api` and `ynab_sync/gocardless_api` are generated from the schemas in `schema/`. To update them, replace a schema with the current one from [YNAB](https://api.ynab.com) or [GoCardless](https://bankaccountdata.gocardless.com/api/v2/swagger.json), and run:

```bash
uv run scripts/generate_clients.py
```

The tables of `transactions.db` are defined in `ynab_sync/tables.py`, and [Alembic](https://alembic.sqlalchemy.org) migrations in `ynab_sync/migrations` create and change them. `sync` applies the ones a database is missing. After changing a table, generate the next migration, with the next number, and check what it does:

```bash
uv run alembic upgrade head
uv run alembic revision --autogenerate --rev-id 0005 -m "describe the change"
uv run ruff format
```

These commands compare the tables with a scratch database, `alembic-scratch.db`, and never touch your own. Delete it if you edit a migration that it already has.
