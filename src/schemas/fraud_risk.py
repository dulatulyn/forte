from pydantic import BaseModel
from typing import List, Optional
from datetime import datetime
from decimal import Decimal


class FraudRiskResponse(BaseModel):
    id: int
    transaction_id: int
    account_id: int
    user_id: int
    model_version: Optional[str]
    probability_fraud: Decimal
    risk_score: int
    top_factors: Optional[List[str]]
    is_fraud: bool
    status: str
    reviewed_by_admin_id: Optional[int]
    reviewed_at: Optional[datetime]
    admin_notes: Optional[str]
    created_at: datetime

    class Config:
        from_attributes = True


class QueuedTransactionResponse(BaseModel):
    fraud_risk: FraudRiskResponse
    transaction: dict
    account: dict
    user: dict

    class Config:
        from_attributes = True


class FraudReviewRequest(BaseModel):
    action: str
    notes: Optional[str] = None


class TransactionHistoryWithRisk(BaseModel):
    transaction_id: int
    amount: Decimal
    currency: str
    transaction_type: str
    status: str
    description: Optional[str]
    created_at: datetime
    risk_score: Optional[int]
    probability_fraud: Optional[Decimal]
    is_fraud: Optional[bool]

    class Config:
        from_attributes = True