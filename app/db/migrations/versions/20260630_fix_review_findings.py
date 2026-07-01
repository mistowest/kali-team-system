"""fix static review findings

Revision ID: 20260630_fix_review_findings
Revises: 20260630_security_hardening_followup
Create Date: 2026-06-30
"""
from typing import Union

revision = "20260630_fix_review_findings"
down_revision: Union[str, None] = "20260630_security_hardening_followup"
branch_labels = None
depends_on = None


def upgrade() -> None:
    # Deliberately conservative data migration.
    # Older deployments used account_status='locked' ambiguously for both
    # temporary lockout and administrative lock. Automatically converting those
    # rows back to active can silently re-enable an account that was locked by an
    # operator. Keep legacy locked rows locked and require explicit admin review.
    pass


def downgrade() -> None:
    pass
