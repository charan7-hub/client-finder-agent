"""Add persistent jobs and schedules."""
from alembic import op
import sqlalchemy as sa

revision = "0003_jobs"
down_revision = "0002_intelligence"
branch_labels = None
depends_on = None


def upgrade():
    existing = set(sa.inspect(op.get_bind()).get_table_names())
    if "jobs" not in existing:
        op.create_table("jobs",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("kind", sa.String(30), nullable=False),
        sa.Column("payload", sa.JSON(), nullable=False),
        sa.Column("status", sa.String(20), nullable=False),
        sa.Column("active_key", sa.String(200), unique=True),
        sa.Column("attempts", sa.Integer()),
        sa.Column("available_at", sa.DateTime(timezone=True)),
        sa.Column("lease_until", sa.DateTime(timezone=True)),
        sa.Column("result", sa.JSON()), sa.Column("error", sa.Text()),
        sa.Column("created_at", sa.DateTime(timezone=True)))
        op.create_index("ix_jobs_status", "jobs", ["status"])
    if "job_schedules" not in existing:
        op.create_table("job_schedules",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("kind", sa.String(30), nullable=False),
        sa.Column("payload", sa.JSON(), nullable=False),
        sa.Column("interval_minutes", sa.Integer(), nullable=False),
        sa.Column("next_run", sa.DateTime(timezone=True), nullable=False),
        sa.Column("enabled", sa.Integer()))


def downgrade():
    raise RuntimeError("Downgrade is disabled to preserve job history")
