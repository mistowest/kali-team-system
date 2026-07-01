"""Administrative security monitoring and blocklist endpoints."""
from __future__ import annotations

from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.session import get_db_session
from app.models.security_ip_block_model import SecurityIPBlock
from app.models.schemas.auth_schemas import HTTPErrorResponse
from app.models.schemas.security_schemas import ManualIPBlockRequest, IPUnblockRequest, SecurityIPBlockResponse
from app.models.user_model import User
from app.security.dependencies import get_current_user, require_recent_auth, require_role
from app.services.security_monitoring_service import SecurityMonitoringService
from app.services.user_service import UserService
from app.repo.user_repo import UserRepository
from app.repo.audit_repo import AuditRepository

router = APIRouter()

@router.get("/ip-blocks", response_model=list[SecurityIPBlockResponse], dependencies=[Depends(require_role("super_admin")), Depends(require_recent_auth())])
async def list_ip_blocks(active: bool = Query(True), limit: int = Query(100, ge=1, le=500), session: AsyncSession = Depends(get_db_session)):
    result = await session.execute(select(SecurityIPBlock).where(SecurityIPBlock.active.is_(active)).order_by(SecurityIPBlock.created_at.desc()).limit(limit))
    return list(result.scalars().all())

@router.post("/ip-blocks", response_model=SecurityIPBlockResponse, dependencies=[Depends(require_role("super_admin")), Depends(require_recent_auth())])
async def manual_block_ip(payload: ManualIPBlockRequest, session: AsyncSession = Depends(get_db_session), current_user: User = Depends(get_current_user)):
    block = await SecurityMonitoringService(session).block_ip(client_addr=payload.client_addr, reason=payload.reason, source_event="manual_admin_block", severity="high", ttl_seconds=payload.ttl_seconds, permanent=payload.permanent, executing_user=current_user.id)
    return block

@router.post("/ip-blocks/{block_id}/unblock", response_model=dict, dependencies=[Depends(require_role("super_admin")), Depends(require_recent_auth())], responses={404: {"model": HTTPErrorResponse}})
async def unblock_ip(block_id: UUID, payload: IPUnblockRequest, session: AsyncSession = Depends(get_db_session), current_user: User = Depends(get_current_user)):
    ok = await SecurityMonitoringService(session).unblock_ip(block_id, actor_id=current_user.id, reason=payload.reason)
    if not ok:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Block not found or already inactive")
    return {"mensagem": "IP block removed"}

@router.post("/users/{user_id}/permanently-delete", response_model=dict, dependencies=[Depends(require_role("super_admin")), Depends(require_recent_auth())])
async def permanently_delete_account(user_id: UUID, payload: IPUnblockRequest, session: AsyncSession = Depends(get_db_session), current_user: User = Depends(get_current_user)):
    service = UserService(UserRepository(session), AuditRepository(session))
    user = await service.update_account_status(user_id, "deleted", actor_id=current_user.id, reason=f"security_admin_permanent_delete: {payload.reason}")
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    return {"mensagem": "Account marked as permanently deleted"}
