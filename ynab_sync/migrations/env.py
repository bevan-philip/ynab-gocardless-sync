"""Run by Alembic, for both ynab-sync and the alembic command."""

from typing import Literal

from alembic import context
from alembic.autogenerate.api import AutogenContext
from sqlalchemy import Connection, TypeDecorator, create_engine

from ynab_sync.tables import Base


def render_item(kind: str, item: object, _: AutogenContext) -> str | Literal[False]:
    # Migrations have to keep working when our own types change
    if kind == "type" and isinstance(item, TypeDecorator):
        return f"sa.{item.impl_instance!r}"
    return False


def migrate(connection: Connection) -> None:
    context.configure(
        connection=connection,
        target_metadata=Base.metadata,
        transactional_ddl=True,  # SQLite can, but Alembic assumes the driver's old default
        compare_server_default=True,
        render_as_batch=True,  # SQLite cannot alter most things in place
        render_item=render_item,
    )
    with context.begin_transaction():
        context.run_migrations()


if connection := context.config.attributes.get("connection"):
    migrate(connection)
else:  # The alembic command compares the tables with a scratch database, never the user's
    with create_engine("sqlite:///alembic-scratch.db", connect_args={"autocommit": False}).begin() as scratch:
        migrate(scratch)
