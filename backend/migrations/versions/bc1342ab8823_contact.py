"""Private contact inbox."""
from alembic import op
import sqlalchemy as sa

revision = "bc1342ab8823"
down_revision = "10fe94bc99d7"


def upgrade():
    op.create_table(
        "contact_messages",
        sa.Column("id", sa.String(), primary_key=True),
        sa.Column("sender", sa.String(), nullable=False),
        sa.Column("created", sa.DateTime(timezone=True), nullable=False),
        sa.Column("topic", sa.String(32), nullable=False),
        sa.Column("message", sa.String(1500), nullable=False),
        sa.Column("reply_to", sa.String(254)),
    )
    op.create_index("contact_rate", "contact_messages", ["sender", "created"])
    op.execute("ALTER TABLE contact_messages ENABLE ROW LEVEL SECURITY")
    op.execute("REVOKE ALL ON contact_messages FROM PUBLIC")


def downgrade():
    op.drop_table("contact_messages")
