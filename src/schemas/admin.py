from pydantic import BaseModel
from typing import Optional
from datetime import datetime


class BlockAccountRequest(BaseModel):
    user_id: int
    reason: str
    admin_notes: Optional[str] = None


class BlockResponse(BaseModel):
    block_id: str
    user_id: int
    reason: str
    is_active: bool
    blocked_at: datetime

    class Config:
        from_attributes = True


class AuditLogResponse(BaseModel):
    id: int
    action: str
    entity_type: str
    entity_id: Optional[int]
    user_id: Optional[int]
    admin_id: Optional[int]
    details: Optional[str]
    created_at: datetime

    class Config:
        from_attributes = True


class SupportTicketRequest(BaseModel):
    block_id: str
    message: str


class SupportTicketResponse(BaseModel):
    ticket_id: str
    block_id: str
    user_id: int
    message: str
    admin_response: Optional[str]
    status: str
    created_at: datetime

    class Config:
        from_attributes = True


class RespondToTicketRequest(BaseModel):
    response: str
    resolve: bool = False


class CardTransferRequest(BaseModel):
    from_card_number: str
    to_card_number: str
    amount: float
    description: Optional[str] = ""
