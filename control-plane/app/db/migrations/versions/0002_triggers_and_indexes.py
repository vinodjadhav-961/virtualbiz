"""Add updated_at triggers and performance indexes

Revision ID: 0002_triggers_and_indexes
Revises: 0001_initial_schema
Create Date: 2026-02-19 01:00:00.000000
"""
from __future__ import annotations

from alembic import op
import sqlalchemy as sa

revision = "0002_triggers_and_indexes"
down_revision = "0001_initial_schema"
branch_labels = None
depends_on = None

# Tables that need auto-updated updated_at
TIMESTAMPED_TABLES = [
    "users", "businesses", "departments", "agents",
    "tool_integrations", "tasks", "budgets", "execution_nodes",
]


def upgrade() -> None:
    # ── updated_at trigger function ────────────────────────────────────────────
    op.execute("""
        CREATE OR REPLACE FUNCTION set_updated_at()
        RETURNS TRIGGER AS $$
        BEGIN
            NEW.updated_at = NOW();
            RETURN NEW;
        END;
        $$ LANGUAGE plpgsql;
    """)

    # Attach trigger to each timestamped table
    for table in TIMESTAMPED_TABLES:
        op.execute(f"""
            CREATE TRIGGER trg_{table}_updated_at
            BEFORE UPDATE ON {table}
            FOR EACH ROW EXECUTE FUNCTION set_updated_at();
        """)

    # ── Composite indexes for common query patterns ────────────────────────────
    # Tasks: filter by business + status (most common dashboard query)
    op.create_index(
        "ix_tasks_business_status",
        "tasks",
        ["business_id", "status"],
    )

    # Tasks: filter by agent + status (agent detail view)
    op.create_index(
        "ix_tasks_agent_status",
        "tasks",
        ["agent_id", "status"],
    )

    # Audit logs: business + timestamp (log viewer, newest first)
    op.create_index(
        "ix_audit_logs_business_created",
        "audit_logs",
        ["business_id", "created_at"],
    )

    # Agents: filter active agents by business
    op.create_index(
        "ix_agents_business_status",
        "agents",
        ["business_id", "status"],
    )

    # Tool integrations: active tools per business (agent startup lookup)
    op.create_index(
        "ix_tool_integrations_business_status",
        "tool_integrations",
        ["business_id", "status"],
    )

    # ── Partial index: only pending/queued tasks (for node polling) ────────────
    op.execute("""
        CREATE INDEX ix_tasks_queued_partial
        ON tasks (business_id, created_at ASC)
        WHERE status IN ('queued', 'pending');
    """)

    # ── Text search index on task title ───────────────────────────────────────
    op.execute("""
        CREATE INDEX ix_tasks_title_search
        ON tasks USING gin(to_tsvector('english', title));
    """)

    # ── Budget lookup for agent ────────────────────────────────────────────────
    op.create_index(
        "ix_budgets_agent_id",
        "budgets",
        ["agent_id"],
    )


def downgrade() -> None:
    # Drop indexes
    op.drop_index("ix_budgets_agent_id", "budgets")
    op.execute("DROP INDEX IF EXISTS ix_tasks_title_search")
    op.execute("DROP INDEX IF EXISTS ix_tasks_queued_partial")
    op.drop_index("ix_tool_integrations_business_status", "tool_integrations")
    op.drop_index("ix_agents_business_status", "agents")
    op.drop_index("ix_audit_logs_business_created", "audit_logs")
    op.drop_index("ix_tasks_agent_status", "tasks")
    op.drop_index("ix_tasks_business_status", "tasks")

    # Drop triggers
    for table in reversed(TIMESTAMPED_TABLES):
        op.execute(f"DROP TRIGGER IF EXISTS trg_{table}_updated_at ON {table}")

    op.execute("DROP FUNCTION IF EXISTS set_updated_at()")
