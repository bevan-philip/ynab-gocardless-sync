"""Add imported_transaction.replaced."""

import sqlalchemy as sa
from alembic import op

revision = "0002"
down_revision = "0001"


def upgrade() -> None:
    op.add_column(
        "imported_transaction", sa.Column("replaced", sa.Integer(), server_default=sa.text("0"), nullable=False)
    )
