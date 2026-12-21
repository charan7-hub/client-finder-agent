"""Add website research and business analysis records."""
from alembic import op
import sqlalchemy as sa

revision = "0002_intelligence"
down_revision = "0001_crm"
branch_labels = None
depends_on = None


def upgrade():
    if "lead_intelligence" in sa.inspect(op.get_bind()).get_table_names():
        return
    op.create_table("lead_intelligence",
        sa.Column("lead_id", sa.Integer(), sa.ForeignKey("leads.id"), primary_key=True),
        sa.Column("website", sa.Text()), sa.Column("markdown", sa.Text()),
        sa.Column("report", sa.JSON()),
        sa.Column("researched_at", sa.DateTime(timezone=True)),
        sa.Column("analysed_at", sa.DateTime(timezone=True)))


def downgrade():
    raise RuntimeError("Downgrade is disabled to preserve research records")
