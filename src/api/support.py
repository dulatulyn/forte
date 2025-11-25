from fastapi import APIRouter, HTTPException, Depends, status
from sqlalchemy.ext.asyncio import AsyncSession
import secrets

from ..schemas.admin import SupportTicketRequest, SupportTicketResponse
from ..repositories.admin import AdminRepository
from ..auth.security import get_current_user_id
from ..db.session import get_db

router = APIRouter()


@router.post("/create-ticket", response_model=SupportTicketResponse)
async def create_support_ticket(
    request: SupportTicketRequest,
    current_user_id: int = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db)
):
    admin_repo = AdminRepository(db)

    block = await admin_repo.get_block_by_id(request.block_id)
    if not block:
        raise HTTPException(status_code=404, detail="Block ID not found")

    if block.user_id != current_user_id:
        raise HTTPException(status_code=403, detail="This block does not belong to you")

    ticket_id = f"TKT-{secrets.token_hex(6).upper()}"

    ticket = await admin_repo.create_support_ticket(
        ticket_id=ticket_id,
        block_id=request.block_id,
        user_id=current_user_id,
        message=request.message
    )

    await db.commit()

    return ticket


@router.get("/my-tickets", response_model=list[SupportTicketResponse])
async def get_my_tickets(
    current_user_id: int = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db)
):
    from sqlalchemy import select
    from ..models.support_ticket import SupportTicket

    result = await db.execute(
        select(SupportTicket).where(SupportTicket.user_id == current_user_id)
    )
    tickets = list(result.scalars().all())

    return tickets
