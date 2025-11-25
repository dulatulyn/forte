from pydantic import BaseModel
from typing import Optional
from decimal import Decimal
from datetime import datetime


class TransferRequest(BaseModel):
    from_card_number: str
    to_card_number: str
    amount: Decimal
    description: Optional[str] = ""


class TransactionResponse(BaseModel):
    id: int
    from_account_id: Optional[int]
    to_account_id: Optional[int]
    amount: Decimal
    currency: str
    transaction_type: str
    status: str
    description: Optional[str]
    created_at: Optional[datetime]

    class Config:
        from_attributes = True
