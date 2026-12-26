"""Preserve previous games while supporting gated daily rounds."""

from alembic import op
import sqlalchemy as sa

revision = "fdc401a3d712"
down_revision = "f1da2394ac07"


def upgrade():
    op.add_column("daily_puzzles", sa.Column("levels", sa.JSON()))
    op.add_column("game_attempts", sa.Column("run", sa.JSON()))
    op.add_column(
        "attempt_guesses",
        sa.Column("stage", sa.Integer(), nullable=False, server_default="1"),
    )
    op.create_unique_constraint(
        "guess_by_stage", "attempt_guesses", ["attempt", "stage", "year"]
    )
    op.drop_constraint(
        "attempt_guesses_attempt_year_key", "attempt_guesses", type_="unique"
    )


def downgrade():
    # Fail atomically if a multi-round history cannot fit the old schema.
    op.create_unique_constraint(
        "attempt_guesses_attempt_year_key", "attempt_guesses", ["attempt", "year"]
    )
    op.drop_constraint("guess_by_stage", "attempt_guesses", type_="unique")
    op.drop_column("attempt_guesses", "stage")
    op.drop_column("game_attempts", "run")
    op.drop_column("daily_puzzles", "levels")
