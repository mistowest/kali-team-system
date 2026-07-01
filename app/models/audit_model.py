"""
Audit model for security events and user changes.
"""
import uuid
from typing import Optional
from sqlalchemy import String, Text, DateTime, ForeignKey
from sqlalchemy.dialects.postgresql import UUID, JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base
from app.models.user_model import User


class SecurityEventLog(Base):
    """
    Audit log for security events.

    Records events like login attempts, privilege escalation attempts,
    and suspicious access attempts.

    Attributes:
        event_type: Type of security event
        severity: Severity level of the event
        table_name: Database table related to the event (if applicable)
        operation: Type of operation (INSERT, UPDATE, DELETE, etc.)
        executing_user: User who performed the action (if authenticated)
        query_text: SQL query that triggered the event (if applicable)
        client_addr: IP address of the client
        details: Additional JSON details about the event
    """
    __tablename__ = "security_event_log"
    __table_args__ = {'schema': 'app_audit'}

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
        unique=True,
        nullable=False
    )

    event_type: Mapped[str] = mapped_column(
        String(100),
        nullable=False,
        index=True,
        comment="Type of security event (e.g., login_failed, privilege_escalation)"
    )

    severity: Mapped[str] = mapped_column(
        String(20),
        nullable=False,
        comment="Severity level: low, medium, high, critical"
    )

    table_name: Mapped[Optional[str]] = mapped_column(
        String(100),
        nullable=True,
        comment="Database table related to the event"
    )

    operation: Mapped[Optional[str]] = mapped_column(
        String(20),
        nullable=True,
        comment="Operation type: INSERT, UPDATE, DELETE, SELECT"
    )

    executing_user: Mapped[Optional[uuid.UUID]] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("usuarios.id"),
        nullable=True,
        comment="User who performed the action"
    )

    query_text: Mapped[Optional[Text]] = mapped_column(
        Text,
        nullable=True,
        comment="SQL query that triggered the event"
    )

    client_addr: Mapped[Optional[str]] = mapped_column(
        String(45),  # IPv6 address length
        nullable=True,
        comment="Client IP address"
    )

    details: Mapped[Optional[JSONB]] = mapped_column(
        JSONB,
        nullable=True,
        comment="Additional event details in JSON format"
    )

    previous_hash: Mapped[Optional[str]] = mapped_column(
        String(64),
        nullable=True,
        comment="Previous event hash for tamper-evident audit chain"
    )

    event_hash: Mapped[Optional[str]] = mapped_column(
        String(64),
        nullable=True,
        unique=True,
        comment="HMAC hash over security event fields and previous hash"
    )

    # Relationship
    user: Mapped[Optional["User"]] = relationship("User", lazy="selectin")


class UserChangesLog(Base):
    """
    Audit log for user-specific changes (password, role changes).
    Maintains old and new state for complete traceability.

    Attributes:
        table_name: Name of the table being audited
        operation: Type of operation performed
        executing_user: User who performed the change
        old_row: JSON representation of row before change
        new_row: JSON representation of row after change
    """
    __tablename__ = "user_changes_log"
    __table_args__ = {'schema': 'app_audit'}

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
        unique=True,
        nullable=False
    )

    table_name: Mapped[str] = mapped_column(
        String(100),
        nullable=False,
        comment="Table being audited (typically 'usuarios')"
    )

    operation: Mapped[str] = mapped_column(
        String(20),
        nullable=False,
        comment="Operation: INSERT, UPDATE, DELETE"
    )

    executing_user: Mapped[Optional[uuid.UUID]] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("usuarios.id"),
        nullable=True,
        comment="User who made the change"
    )

    old_row: Mapped[Optional[JSONB]] = mapped_column(
        JSONB,
        nullable=True,
        comment="State of row before change"
    )

    new_row: Mapped[Optional[JSONB]] = mapped_column(
        JSONB,
        nullable=True,
        comment="State of row after change"
    )

    previous_hash: Mapped[Optional[str]] = mapped_column(String(64), nullable=True)
    event_hash: Mapped[Optional[str]] = mapped_column(String(64), nullable=True, unique=True)

    # Relationship
    user: Mapped[Optional["User"]] = relationship("User", lazy="selectin")