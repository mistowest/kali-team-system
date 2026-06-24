"""
Audit repository for security event logging.
"""
from typing import Optional
from uuid import UUID

from sqlalchemy import insert
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.audit_model import SecurityEventLog, UserChangesLog


class AuditRepository:
    """
    Repository for audit logging operations.
    Handles writing to audit tables in app_audit schema.
    """

    def __init__(self, session: AsyncSession):
        """
        Initialize audit repository.

        Args:
            session: Async database session
        """
        self.session = session

    async def log_security_event(
        self,
        event_type: str,
        severity: str,
        table_name: Optional[str] = None,
        operation: Optional[str] = None,
        executing_user: Optional[UUID] = None,
        query_text: Optional[str] = None,
        client_addr: Optional[str] = None,
        details: Optional[dict] = None
    ) -> SecurityEventLog:
        """
        Log a security event to the security_event_log table.

        Args:
            event_type: Type of security event
            severity: Severity level (low, medium, high, critical)
            table_name: Related table name (optional)
            operation: Operation type (optional)
            executing_user: User who performed action (optional)
            query_text: SQL query that triggered event (optional)
            client_addr: Client IP address (optional)
            details: Additional details as dict (optional)

        Returns:
            SecurityEventLog: Created audit record
        """
        stmt = insert(SecurityEventLog).values(
            event_type=event_type,
            severity=severity,
            table_name=table_name,
            operation=operation,
            executing_user=executing_user,
            query_text=query_text,
            client_addr=client_addr,
            details=details
        )
        result = await self.session.execute(stmt)
        await self.session.commit()

        # Get the inserted record
        return await self.session.get(SecurityEventLog, result.inserted_primary_key[0])

    async def log_user_change(
        self,
        table_name: str,
        operation: str,
        executing_user: Optional[UUID] = None,
        old_row: Optional[dict] = None,
        new_row: Optional[dict] = None
    ) -> UserChangesLog:
        """
        Log a user change to the user_changes_log table.

        Args:
            table_name: Name of table being audited
            operation: Operation type (INSERT, UPDATE, DELETE)
            executing_user: User who made the change (optional)
            old_row: Row state before change (optional)
            new_row: Row state after change (optional)

        Returns:
            UserChangesLog: Created audit record
        """
        stmt = insert(UserChangesLog).values(
            table_name=table_name,
            operation=operation,
            executing_user=executing_user,
            old_row=old_row,
            new_row=new_row
        )
        result = await self.session.execute(stmt)
        await self.session.commit()

        # Get the inserted record
        return await self.session.get(UserChangesLog, result.inserted_primary_key[0])