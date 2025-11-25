from fastapi import APIRouter, HTTPException, Depends, status, Header
from typing import List
from sqlalchemy.ext.asyncio import AsyncSession
import secrets

from ..schemas.admin import (
    BlockAccountRequest, BlockResponse, AuditLogResponse,
    SupportTicketResponse, RespondToTicketRequest
)
from ..repositories.admin import AdminRepository
from ..repositories.user import UserRepository
from ..models.support_ticket import TicketStatus
from ..utils.email import EmailService
from ..utils.audit import AuditService
from ..core.Config import settings
from ..db.session import get_db

router = APIRouter()


async def verify_admin(x_admin_secret: str = Header(...)):
    if x_admin_secret != settings.MY_ADMIN_SECRET:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Invalid admin credentials"
        )
    return True


@router.get("/audit-logs", response_model=List[AuditLogResponse])
async def get_audit_logs(
    limit: int = 100,
    offset: int = 0,
    db: AsyncSession = Depends(get_db),
    _: bool = Depends(verify_admin)
):
    admin_repo = AdminRepository(db)
    logs = await admin_repo.get_audit_logs(limit, offset)
    return logs


@router.post("/block-account", response_model=BlockResponse)
async def block_account(
    request: BlockAccountRequest,
    db: AsyncSession = Depends(get_db),
    _: bool = Depends(verify_admin)
):
    admin_repo = AdminRepository(db)
    user_repo = UserRepository(db)

    user = await user_repo.get_user_by_id(request.user_id)
    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    block_id = f"BLK-{secrets.token_hex(6).upper()}"

    block = await admin_repo.create_block(
        block_id=block_id,
        user_id=request.user_id,
        reason=request.reason,
        admin_notes=request.admin_notes
    )

    await AuditService.log(
        db=db,
        action="BLOCK_ACCOUNT",
        entity_type="user",
        entity_id=request.user_id,
        admin_id=1,
        details={"block_id": block_id, "reason": request.reason}
    )

    await db.commit()

    EmailService.send_block_notification(user.email, block_id, request.reason)

    return block


@router.get("/blocks", response_model=List[BlockResponse])
async def get_active_blocks(
    db: AsyncSession = Depends(get_db),
    _: bool = Depends(verify_admin)
):
    admin_repo = AdminRepository(db)
    blocks = await admin_repo.get_active_blocks()
    return blocks


@router.post("/unblock-account/{block_id}")
async def unblock_account(
    block_id: str,
    db: AsyncSession = Depends(get_db),
    _: bool = Depends(verify_admin)
):
    admin_repo = AdminRepository(db)
    user_repo = UserRepository(db)

    block = await admin_repo.get_block_by_id(block_id)
    if not block:
        raise HTTPException(status_code=404, detail="Block not found")

    user = await user_repo.get_user_by_id(block.user_id)
    success = await admin_repo.unblock_account(block_id)

    if success:
        await AuditService.log(
            db=db,
            action="UNBLOCK_ACCOUNT",
            entity_type="user",
            entity_id=block.user_id,
            admin_id=1,
            details={"block_id": block_id}
        )
        await db.commit()

        if user:
            EmailService.send_unblock_notification(user.email, block_id)

        return {"message": "Account unblocked successfully", "block_id": block_id}

    raise HTTPException(status_code=400, detail="Failed to unblock account")


@router.get("/support-tickets", response_model=List[SupportTicketResponse])
async def get_support_tickets(
    ticket_status: str = None,
    db: AsyncSession = Depends(get_db),
    _: bool = Depends(verify_admin)
):
    admin_repo = AdminRepository(db)
    status_filter = TicketStatus(ticket_status) if ticket_status else None
    tickets = await admin_repo.get_support_tickets(status_filter)
    return tickets


@router.post("/support-tickets/{ticket_id}/respond")
async def respond_to_ticket(
    ticket_id: str,
    request: RespondToTicketRequest,
    db: AsyncSession = Depends(get_db),
    _: bool = Depends(verify_admin)
):
    admin_repo = AdminRepository(db)

    new_status = TicketStatus.RESOLVED if request.resolve else TicketStatus.IN_PROGRESS

    success = await admin_repo.respond_to_ticket(
        ticket_id=ticket_id,
        response=request.response,
        status=new_status
    )

    if success:
        await AuditService.log(
            db=db,
            action="RESPOND_TICKET",
            entity_type="support_ticket",
            admin_id=1,
            details={"ticket_id": ticket_id, "resolved": request.resolve}
        )
        await db.commit()
        return {"message": "Response sent successfully"}

    raise HTTPException(status_code=404, detail="Ticket not found")
