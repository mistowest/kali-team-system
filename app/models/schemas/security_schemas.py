"""Security monitoring API schemas."""
from __future__ import annotations

from datetime import datetime
from typing import Optional
from uuid import UUID

from pydantic import BaseModel, Field

class ManualIPBlockRequest(BaseModel):
    client_addr: str = Field(..., min_length=3, max_length=45)
    reason: str = Field(..., min_length=8, max_length=300)
    permanent: bool = False
    ttl_seconds: Optional[int] = Field(None, ge=60, le=31_536_000)

class IPUnblockRequest(BaseModel):
    reason: str = Field(..., min_length=8, max_length=300)

class SecurityIPBlockResponse(BaseModel):
    id: UUID
    client_addr: str
    reason: str
    source_event: str
    severity: str
    blocked_until: Optional[datetime] = None
    permanent: bool
    active: bool
    created_at: datetime
    unblocked_at: Optional[datetime] = None

    class Config:
        from_attributes = True
