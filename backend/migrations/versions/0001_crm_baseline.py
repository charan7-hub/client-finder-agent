"""Baseline the CRM tables, preserving existing local records."""
from alembic import op
import sqlalchemy as sa

revision = "0001_crm"
down_revision = None
branch_labels = None
depends_on = None


def upgrade():
    # Existing installations may have tables created by the original application.
    existing = set(sa.inspect(op.get_bind()).get_table_names())
    def create(name, *columns):
        if name not in existing:
            op.create_table(name, sa.Column("id", sa.Integer(), primary_key=True), *columns)

    def lead_fk(unique=False):
        return sa.Column("lead_id", sa.Integer(), sa.ForeignKey("leads.id"), unique=unique)

    def timestamp():
        return sa.Column("created_at", sa.DateTime(timezone=True))

    create("leads", sa.Column("company", sa.String(200), nullable=False),
           sa.Column("contact", sa.String(200)), sa.Column("email", sa.String(320), unique=True),
           sa.Column("industry", sa.String(100)), sa.Column("status", sa.String(40)),
           sa.Column("source", sa.String(100)), timestamp())
    create("research", lead_fk(True), sa.Column("summary", sa.Text()),
           sa.Column("evidence_url", sa.Text()), sa.Column("evidence_excerpt", sa.Text()),
           sa.Column("unknowns", sa.Text()), timestamp())
    create("drafts", lead_fk(), sa.Column("subject", sa.String(300)),
           sa.Column("body", sa.Text()), sa.Column("status", sa.String(30)), timestamp())
    create("followups", lead_fk(), sa.Column("due_at", sa.DateTime(timezone=True)),
           sa.Column("status", sa.String(30)))
    create("activities", lead_fk(), sa.Column("action", sa.String(100)), timestamp())
    create("lead_notes", lead_fk(), sa.Column("body", sa.Text(), nullable=False), timestamp())
    create("business_sources", lead_fk(), sa.Column("source_key", sa.String(120), unique=True, nullable=False),
           sa.Column("latitude", sa.Float()), sa.Column("longitude", sa.Float()),
           sa.Column("address", sa.Text()), sa.Column("website", sa.Text()), sa.Column("source_url", sa.Text()))
    for table in ("lead_notes", "business_sources"):
        if table not in existing:
            op.create_index("ix_" + table + "_lead_id", table, ["lead_id"])


def downgrade():
    raise RuntimeError("Baseline downgrade is disabled to preserve existing CRM data")
