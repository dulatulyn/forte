from sqlalchemy import Column, Integer, String, Numeric, Boolean, DateTime, ForeignKey, Text, JSON
from sqlalchemy.orm import relationship
from datetime import datetime
from enum import Enum

from ..db.base import Base


class FraudRiskStatus(str, Enum):
    QUEUED = "queued"
    APPROVED = "approved"
    REJECTED = "rejected"
    AUTO_APPROVED = "auto_approved"
    AUTO_BLOCKED = "auto_blocked"


class FraudRisk(Base):
    __tablename__ = "fraud_risks"

    id = Column(Integer, primary_key=True, index=True)
    transaction_id = Column(Integer, ForeignKey("transactions.id"), nullable=False)
    account_id = Column(Integer, ForeignKey("accounts.id"), nullable=False)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    
    model_version = Column(String, nullable=True)
    probability_fraud = Column(Numeric(5, 4), nullable=False)
    risk_score = Column(Integer, nullable=False)
    top_factors = Column(JSON, nullable=True)
    is_fraud = Column(Boolean, default=False)
    
    status = Column(String, default=FraudRiskStatus.QUEUED.value)
    reviewed_by_admin_id = Column(Integer, nullable=True)
    reviewed_at = Column(DateTime, nullable=True)
    admin_notes = Column(Text, nullable=True)
    
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    transaction = relationship("Transaction")
    account = relationship("Account")
    user = relationship("User")