"""Seed data: allowed tool names, default admin user support

Revision ID: 0003_seed_data
Revises: 0002_triggers_and_indexes
Create Date: 2026-02-19 02:00:00.000000
"""
from __future__ import annotations

from alembic import op
import sqlalchemy as sa

revision = "0003_seed_data"
down_revision = "0002_triggers_and_indexes"
branch_labels = None
depends_on = None

# Allowed tool names enforced at DB level via CHECK constraint
ALLOWED_TOOLS = ("gmail", "stripe", "webhook", "http")

# Valid agent model types
VALID_MODEL_TYPES = ("local", "cloud")

# Valid task statuses
VALID_TASK_STATUSES = (
    "pending", "queued", "running", "completed", "failed", "cancelled"
)

# Valid priorities
VALID_PRIORITIES = ("low", "normal", "high", "critical")


def upgrade() -> None:
    # ── Add CHECK constraints for domain integrity ─────────────────────────────
    tools_check = "', '".join(ALLOWED_TOOLS)
    op.execute(f"""
        ALTER TABLE tool_integrations
        ADD CONSTRAINT chk_tool_name
        CHECK (tool_name IN ('{tools_check}'));
    """)

    model_types_check = "', '".join(VALID_MODEL_TYPES)
    op.execute(f"""
        ALTER TABLE agents
        ADD CONSTRAINT chk_model_type
        CHECK (model_type IN ('{model_types_check}'));
    """)

    op.execute(f"""
        ALTER TABLE agents
        ADD CONSTRAINT chk_temperature
        CHECK (temperature >= 0 AND temperature <= 2);
    """)

    op.execute(f"""
        ALTER TABLE agents
        ADD CONSTRAINT chk_max_tokens
        CHECK (max_tokens >= 256 AND max_tokens <= 32768);
    """)

    statuses_check = "', '".join(VALID_TASK_STATUSES)
    op.execute(f"""
        ALTER TABLE tasks
        ADD CONSTRAINT chk_task_status
        CHECK (status IN ('{statuses_check}'));
    """)

    priorities_check = "', '".join(VALID_PRIORITIES)
    op.execute(f"""
        ALTER TABLE tasks
        ADD CONSTRAINT chk_task_priority
        CHECK (priority IN ('{priorities_check}'));
    """)

    op.execute("""
        ALTER TABLE businesses
        ADD CONSTRAINT chk_monthly_revenue_goal
        CHECK (monthly_revenue_goal >= 0);
    """)

    op.execute("""
        ALTER TABLE budgets
        ADD CONSTRAINT chk_total_cap
        CHECK (total_cap > 0);
    """)

    op.execute("""
        ALTER TABLE budgets
        ADD CONSTRAINT chk_alert_threshold
        CHECK (alert_threshold >= 0 AND alert_threshold <= 100);
    """)

    # ── Unique constraint: one budget per scope ───────────────────────────────
    # (business-level budget should be unique per business per type)
    op.execute("""
        CREATE UNIQUE INDEX ix_budgets_unique_business_type
        ON budgets (business_id, budget_type)
        WHERE agent_id IS NULL AND department_id IS NULL;
    """)

    # ── View: live tasks (running or queued) for dashboard ────────────────────
    op.execute("""
        CREATE OR REPLACE VIEW live_tasks AS
        SELECT
            t.id,
            t.business_id,
            t.agent_id,
            t.title,
            t.status,
            t.priority,
            t.actual_cost,
            t.created_at,
            t.started_at,
            a.name AS agent_name
        FROM tasks t
        LEFT JOIN agents a ON t.agent_id = a.id
        WHERE t.status IN ('queued', 'running');
    """)


def downgrade() -> None:
    op.execute("DROP VIEW IF EXISTS live_tasks")
    op.execute("DROP INDEX IF EXISTS ix_budgets_unique_business_type")

    op.execute("ALTER TABLE budgets DROP CONSTRAINT IF EXISTS chk_alert_threshold")
    op.execute("ALTER TABLE budgets DROP CONSTRAINT IF EXISTS chk_total_cap")
    op.execute("ALTER TABLE businesses DROP CONSTRAINT IF EXISTS chk_monthly_revenue_goal")
    op.execute("ALTER TABLE tasks DROP CONSTRAINT IF EXISTS chk_task_priority")
    op.execute("ALTER TABLE tasks DROP CONSTRAINT IF EXISTS chk_task_status")
    op.execute("ALTER TABLE agents DROP CONSTRAINT IF EXISTS chk_max_tokens")
    op.execute("ALTER TABLE agents DROP CONSTRAINT IF EXISTS chk_temperature")
    op.execute("ALTER TABLE agents DROP CONSTRAINT IF EXISTS chk_model_type")
    op.execute("ALTER TABLE tool_integrations DROP CONSTRAINT IF EXISTS chk_tool_name")
