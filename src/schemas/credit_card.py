from pydantic import BaseModel
from typing import Optional
from datetime import date, datetime


class CreateCreditCardRequest(BaseModel):
    account_id: Optional[int] = None


class CreditCardResponse(BaseModel):
    id: int
    user_id: int
    account_id: int
    card_number: str
    cvv: str
    expiry_date: date
    cardholder_name: str
    is_active: bool
    created_at: Optional[datetime]

    class Config:
        from_attributes = True
