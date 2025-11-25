from pydantic import BaseModel
from typing import Optional
from decimal import Decimal
from datetime import datetime


class AccountResponse(BaseModel):
    id: int
    account_number: str
    balance: Decimal
    currency: str
    is_active: bool
    created_at: Optional[datetime]

    class Config:
        from_attributes = True


class CreateAccountRequest(BaseModel):
    pass


class DepositRequest(BaseModel):
    card_number: str
    amount: Decimal
    description: Optional[str] = ""
