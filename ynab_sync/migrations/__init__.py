"""Brings a database up to date with the tables, using Alembic."""

from alembic import command
from alembic.config import Config
from alembic.util import CommandError
from sqlalchemy import Connection

from ynab_sync.errors import SyncError


def upgrade(connection: Connection) -> None:
    """Apply the migrations a database does not have yet, as part of the connection's transaction."""
    config = Config()
    config.set_main_option("script_location", "ynab_sync:migrations")
    config.attributes["connection"] = connection
    try:
        # Before Alembic, this was the number of migrations applied. They are now the revisions 0001 and 0002.
        if version := connection.exec_driver_sql("PRAGMA user_version").scalar_one():
            command.stamp(config, f"{version:04}")
            connection.exec_driver_sql("PRAGMA user_version = 0")
        command.upgrade(config, "head")
    except CommandError as e:  # It does not know the database's revision
        raise SyncError(f"{connection.engine.url.database} was written by a newer version of ynab-sync") from e
