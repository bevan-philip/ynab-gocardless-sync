"""Brings a database up to date with the tables."""

from sqlalchemy import Connection

from ynab_sync.errors import SyncError

# Each brings a database to the next version
MIGRATIONS = [
    """
CREATE TABLE imported_transaction (
    ynab_account_id TEXT NOT NULL,
    import_id TEXT NOT NULL,
    date TEXT NOT NULL,
    amount INTEGER NOT NULL,
    payee TEXT NOT NULL,
    bank_id TEXT,
    bank_account_id TEXT NOT NULL,
    removed INTEGER NOT NULL,
    PRIMARY KEY (ynab_account_id, import_id)
) STRICT;
""",
    "ALTER TABLE imported_transaction ADD COLUMN replaced INTEGER NOT NULL DEFAULT 0;",
]


def upgrade(connection: Connection) -> None:
    """Apply the migrations a database does not have yet, as part of the connection's transaction."""
    version = connection.exec_driver_sql("PRAGMA user_version").scalar_one()
    if version > len(MIGRATIONS):
        raise SyncError(f"{connection.engine.url.database} was written by a newer version of ynab-sync")
    for number, migration in enumerate(MIGRATIONS[version:], version + 1):
        connection.exec_driver_sql(migration)
        connection.exec_driver_sql(f"PRAGMA user_version = {number}")
