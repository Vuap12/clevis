"""Grant clevis_api SELECT on alembic_version so Diagnostics can show the migration state (#2222).

The table is Alembic's, not a model table, so no earlier grant list named it: as the restricted
API role the diagnostics check always reported "unknown". SELECT only; the entrypoint's
provision_db_roles carries the same grant for roles created after this migration runs.

Revision ID: 0124
Revises: 0123
Create Date: 2026-12-24
"""

from alembic import op

revision = "0124"
down_revision = "0123"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute(
        """
        DO $$
        BEGIN
            IF EXISTS (SELECT FROM pg_roles WHERE rolname = 'clevis_api')
               AND to_regclass('public.alembic_version') IS NOT NULL THEN
                GRANT SELECT ON alembic_version TO clevis_api;
            END IF;
        END
        $$
        """
    )


def downgrade() -> None:
    op.execute(
        """
        DO $$
        BEGIN
            IF EXISTS (SELECT FROM pg_roles WHERE rolname = 'clevis_api')
               AND to_regclass('public.alembic_version') IS NOT NULL THEN
                REVOKE SELECT ON alembic_version FROM clevis_api;
            END IF;
        END
        $$
        """
    )
