from typing import List, Optional
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select
from sqlalchemy.orm import selectinload
from datetime import datetime

from ..models.fraud_risk import FraudRisk, FraudRiskStatus
from .base import BaseRepository


class FraudRiskRepository(BaseRepository):
    def __init__(self, session: AsyncSession):
        super().__init__(session, FraudRisk)

    async def create_fraud_risk(
        self,
        transaction_id: int,
        account_id: int,
        user_id: int,
        model_version: str,
        probability_fraud: float,
        risk_score: int,
        top_factors: List[str],
        is_fraud: bool,
        status: str = FraudRiskStatus.QUEUED.value
    ) -> FraudRisk:
        fraud_risk = FraudRisk(
            transaction_id=transaction_id,
            account_id=account_id,
            user_id=user_id,
            model_version=model_version,
            probability_fraud=probability_fraud,
            risk_score=risk_score,
            top_factors=top_factors,
            is_fraud=is_fraud,
            status=status
        )
        
        self.session.add(fraud_risk)
        await self.session.flush()
        return fraud_risk

    async def get_queued_risks(self, limit: int = 50, offset: int = 0) -> List[FraudRisk]:
        query = (
            select(FraudRisk)
            .options(
                selectinload(FraudRisk.transaction),
                selectinload(FraudRisk.account),
                selectinload(FraudRisk.user)
            )
            .where(FraudRisk.status == FraudRiskStatus.QUEUED.value)
            .order_by(FraudRisk.created_at.desc())
            .offset(offset)
            .limit(limit)
        )
        
        result = await self.session.execute(query)
        return result.scalars().all()

    async def get_fraud_risk_by_transaction_id(self, transaction_id: int) -> Optional[FraudRisk]:
        query = select(FraudRisk).where(FraudRisk.transaction_id == transaction_id)
        result = await self.session.execute(query)
        return result.scalar_one_or_none()

    async def update_fraud_risk_status(
        self,
        fraud_risk_id: int,
        status: str,
        admin_id: Optional[int] = None,
        notes: Optional[str] = None
    ) -> Optional[FraudRisk]:
        query = select(FraudRisk).where(FraudRisk.id == fraud_risk_id)
        result = await self.session.execute(query)
        fraud_risk = result.scalar_one_or_none()
        
        if fraud_risk:
            fraud_risk.status = status
            fraud_risk.reviewed_by_admin_id = admin_id
            fraud_risk.reviewed_at = datetime.utcnow()
            fraud_risk.admin_notes = notes
            fraud_risk.updated_at = datetime.utcnow()
            
            await self.session.flush()
        
        return fraud_risk

    async def get_transaction_history_with_risk(
        self, 
        user_id: int, 
        limit: int = 100
    ) -> List[dict]:
        query = """
        SELECT 
            t.id as transaction_id,
            t.amount,
            t.currency,
            t.transaction_type,
            t.status,
            t.description,
            t.created_at,
            fr.risk_score,
            fr.probability_fraud,
            fr.is_fraud
        FROM transactions t
        LEFT JOIN accounts a ON (t.from_account_id = a.id OR t.to_account_id = a.id)
        LEFT JOIN fraud_risks fr ON fr.transaction_id = t.id
        WHERE a.user_id = :user_id
        ORDER BY t.created_at DESC
        LIMIT :limit
        """
        
        result = await self.session.execute(
            query, 
            {"user_id": user_id, "limit": limit}
        )
        
        return [dict(row) for row in result.fetchall()]