"""Replace imported_transaction.removed and .replaced with .state."""

import sqlalchemy as sa
from alembic import op

revision = "0003"
down_revision = "0002"


def upgrade() -> None:
    op.add_column(
        "imported_transaction", sa.Column("state", sa.Text(), server_default=sa.text("'live'"), nullable=False)
    )
    # Once removed, it does not matter whether it was replaced before
    op.execute("UPDATE imported_transaction SET state = 'superseded' WHERE replaced")
    op.execute("UPDATE imported_transaction SET state = 'removed' WHERE removed")
    # Not in a batch, which would copy the table: the store relies on the order of its rows
    op.drop_column("imported_transaction", "removed")
    op.drop_column("imported_transaction", "replaced")
