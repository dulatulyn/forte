from typing import List, Optional
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, desc
from datetime import datetime

from ..models.audit_log import AuditLog
from ..models.account_block import AccountBlock
from ..models.support_ticket import SupportTicket, TicketStatus


class AdminRepository:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def get_audit_logs(self, limit: int = 100, offset: int = 0) -> List[AuditLog]:
        result = await self.db.execute(
            select(AuditLog)
            .order_by(desc(AuditLog.created_at))
            .limit(limit)
            .offset(offset)
        )
        return list(result.scalars().all())

    async def create_block(
        self,
        block_id: str,
        user_id: int,
        reason: str,
        admin_notes: str = None
    ) -> AccountBlock:
        block = AccountBlock(
            block_id=block_id,
            user_id=user_id,
            reason=reason,
            admin_notes=admin_notes
        )
        self.db.add(block)
        await self.db.flush()
        await self.db.refresh(block)
        return block

    async def get_active_blocks(self) -> List[AccountBlock]:
        result = await self.db.execute(
            select(AccountBlock).where(AccountBlock.is_active == True).order_by(desc(AccountBlock.blocked_at))
        )
        return list(result.scalars().all())

    async def get_block_by_id(self, block_id: str) -> Optional[AccountBlock]:
        result = await self.db.execute(
            select(AccountBlock).where(AccountBlock.block_id == block_id)
        )
        return result.scalar_one_or_none()

    async def unblock_account(self, block_id: str) -> bool:
        block = await self.get_block_by_id(block_id)
        if block and block.is_active:
            block.is_active = False
            block.unblocked_at = datetime.utcnow()
            await self.db.flush()
            return True
        return False

    async def is_user_blocked(self, user_id: int) -> bool:
        result = await self.db.execute(
            select(AccountBlock).where(
                AccountBlock.user_id == user_id,
                AccountBlock.is_active == True
            )
        )
        return result.scalar_one_or_none() is not None

    async def create_support_ticket(
        self,
        ticket_id: str,
        block_id: str,
        user_id: int,
        message: str
    ) -> SupportTicket:
        ticket = SupportTicket(
            ticket_id=ticket_id,
            block_id=block_id,
            user_id=user_id,
            message=message
        )
        self.db.add(ticket)
        await self.db.flush()
        await self.db.refresh(ticket)
        return ticket

    async def get_support_tickets(self, status: TicketStatus = None) -> List[SupportTicket]:
        query = select(SupportTicket).order_by(desc(SupportTicket.created_at))
        if status:
            query = query.where(SupportTicket.status == status)
        result = await self.db.execute(query)
        return list(result.scalars().all())

    async def get_ticket_by_id(self, ticket_id: str) -> Optional[SupportTicket]:
        result = await self.db.execute(
            select(SupportTicket).where(SupportTicket.ticket_id == ticket_id)
        )
        return result.scalar_one_or_none()

    async def respond_to_ticket(self, ticket_id: str, response: str, status: TicketStatus) -> bool:
        ticket = await self.get_ticket_by_id(ticket_id)
        if ticket:
            ticket.admin_response = response
            ticket.status = status
            ticket.updated_at = datetime.utcnow()
            await self.db.flush()
            return True
        return False
