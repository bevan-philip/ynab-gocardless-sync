# YNAB Bank Sync Tool

A desktop app to sync bank transactions from Chase (via GoCardless) to YNAB (You Need a Budget), written in [Blood](https://github.com/anomalyco/blood).

> [!IMPORTANT]
> GoCardless no longer accepts new signups for its Bank Account Data API. You can only use this app if you already have an account with API access.

> [!WARNING]
> Blood is at an early stage, and its TLS implementation has not been audited. This app relies on it to protect your credentials and transactions on their way. It only supports TLS 1.3, and does not use HTTP proxies.

## Installation

These steps are for Ubuntu 24.04 on x86-64. Blood also supports macOS, but this app has not been tried there.

1. Clone this repository
2. Install Blood and what it needs to open a window. This uses `sudo` for system packages, and puts [wgpu-native](https://github.com/gfx-rs/wgpu-native) in `/usr/local`:

```bash
scripts/install-build-tools.sh
```

3. Build the app:

```bash
BLOOD_CC=clang-19 ~/.blood/bin/blood build -o ynab-sync
```

4. Open it:

```bash
./ynab-sync
```

The window needs a graphics driver with Vulkan. Without one, install `mesa-vulkan-drivers`.

## Setting up

You'll need:
- A YNAB personal access token (from YNAB settings)
- GoCardless Secret ID
- GoCardless Secret Key

The Sync tab tells you what to do next:

1. **Settings:** enter your credentials and the date to import transactions from. Press **Find plans** to choose your YNAB plan, then **Save settings**.
2. **Bank:** press **Find banks**, and connect to yours. Give access on your bank's site, or send the link to your phone, and press **Check connection** when you are done.
3. **Accounts:** press **Load accounts**, choose the YNAB account that each bank account goes to, and press **Save accounts**. Each bank account needs its own YNAB account.

## Usage

Press **Sync now** in the Sync tab.

It is safe to do this as often as you like: transactions that are already in YNAB are skipped.

Each sync also looks back 14 days, and corrects YNAB if your bank has added, changed or removed transactions since. See [what happens when my bank changes a transaction](#what-happens-when-my-bank-changes-a-transaction).

If an account could not be synced, the others still are, and the window says what went wrong. Closing the window during a sync lets it finish first.

### Syncing on a schedule
Once everything is set up in the window, this syncs without one:

```bash
./ynab-sync sync
```

It only writes something if there is something for you to do, and exits with 0 if every account was synced. If another sync is running, it stops with an error and changes nothing.

With cron, which sends what it writes as mail if your system is set up for that, add a line such as this with `crontab -e`:

```
17 7,19 * * * /path/to/ynab-sync sync
```

With systemd, a timer also catches up if the computer was off. Put this in `~/.config/systemd/user/ynab-sync.service`:

```ini
[Service]
Type=oneshot
ExecStart=/path/to/ynab-sync sync
```

And this in `~/.config/systemd/user/ynab-sync.timer`:

```ini
[Timer]
OnCalendar=*-*-* 07,19:17
Persistent=true

[Install]
WantedBy=timers.target
```

Then start it:

```bash
systemctl --user daemon-reload && systemctl --user enable --now ynab-sync.timer
```

`journalctl --user -u ynab-sync` shows what it wrote. Syncs only run while you are logged in, unless you run `loginctl enable-linger`.

Banks limit how often their data can be fetched, so do not sync more than a few times a day. You still have to renew access to your bank in the window.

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
- Chase Bank UK is the one bank this has been actually tested on, with the Python version of this app.
- You need to perform the actual linking process on your phone: so send the link in the Bank tab to your phone, somehow.

### Does this link transactions between accounts?
No, you'll have to manually link those transactions in YNAB. This sadly also means it'll duplicate transactions between accounts on both ends.

(It might be better to only link your current accounts.)

### How often can I do this?
Banks limit how often GoCardless can fetch each account, [to as few as four times a day](https://docs.gocardless.com/docs/bank-account-data). If you reach the limit, the error says how long to wait. See also [how your usage is calculated](https://bankaccountdata.zendesk.com/hc/en-gb/articles/11528933493916-Bank-Account-Data-API-Usage-how-is-your-usage-number-calculated).

### Renewing API access
Access to your bank expires, after 90 days by default, and the Sync tab will tell you when it has. Connect to your bank again in Bank, and then check your accounts in Accounts. In between, the app does not sync, because it does not know the accounts of the new connection yet.

### Upgrading from the command-line version
This is a new app, which does not continue from the files of the old one. Move `~/.ynab_sync` somewhere else, and set up again. Use a recent start date: older transactions that you have since changed may be imported again. Delete the old files when you no longer need them, as they hold your API keys.

## Development

GitHub Actions runs these checks on pull requests and pushes to `main`:

```bash
export PATH="$HOME/.blood/bin:$PATH" BLOOD_CC=clang-19
blood check --frozen --all-errors
blood lint --frozen
blood test --frozen
blood build --frozen -o ynab-sync
```

After a successful push to `main`, download the app from the `ynab-sync-linux-x86_64` artifact on the workflow run's summary page. Put `libwgpu_native.so` in `/usr/local/lib`, and make `ynab-sync` executable.

Everything is in `src/`, and tests are in the `_tests.blood` file next to what they test. `worker.blood` does the slow work away from the window. All requests go through the `Api` service in `api.blood`, which the tests replace with the fakes in `fakes_tests.blood`.

`gocardless_client.blood` and `ynab_client.blood` are generated from the OpenAPI schemas in `schema/`. To update an API, replace its schema with the current one from [YNAB](https://api.ynab.com) or [GoCardless](https://bankaccountdata.gocardless.com/api/v2/swagger.json). To call another endpoint or read another field, add it to `clients` in `generate_clients.blood`. Then write the clients again:

```bash
blood run src/generate_clients.blood
```

A test fails if they are out of date. The tests also check what is sent to the APIs, and what the fakes answer, against the same schemas.

Some tests try random examples, from a fixed seed. When one fails, it shows the simplest example it could find. To look for new failures, change the seed in the test.

The tables of `transactions.db` are made by `MIGRATIONS` in `store.blood`, which Blood's `sql.migrate` applies. To change a table, add a migration with the next version, and never edit one that was released: databases that already have it would be refused.
