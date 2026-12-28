"""Create account_sync."""

import sqlalchemy as sa
from alembic import op

revision = "0004"
down_revision = "0003"


def upgrade() -> None:
    op.create_table(
        "account_sync",
        sa.Column("ynab_account_id", sa.Text(), nullable=False),
        sa.Column("start_date", sa.Text(), nullable=False),
        sa.Column("last_sync", sa.Text(), nullable=False),
        sa.PrimaryKeyConstraint("ynab_account_id"),
        sqlite_strict=True,
    )
