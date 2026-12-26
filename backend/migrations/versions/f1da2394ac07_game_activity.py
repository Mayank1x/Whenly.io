"""Timestamp of the latest game action, without browser polling."""
from alembic import op
import sqlalchemy as sa

revision = "f1da2394ac07"
down_revision = "bc1342ab8823"


def upgrade():
    op.add_column("game_attempts", sa.Column("last_action", sa.DateTime(timezone=True)))
    op.create_index("ix_game_attempts_last_action", "game_attempts", ["last_action"])
    op.create_index("ix_open_daily", "game_attempts", ["ranked_day"],
                    postgresql_where=sa.text("finished = false and ranked_day is not null"))


def downgrade():
    op.drop_index("ix_open_daily", table_name="game_attempts")
    op.drop_index("ix_game_attempts_last_action", table_name="game_attempts")
    op.drop_column("game_attempts", "last_action")
