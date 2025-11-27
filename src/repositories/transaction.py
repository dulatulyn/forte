from typing import List, Optional
from decimal import Decimal
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, or_

from .base import TransactionRepositoryInterface
from ..models.transaction import Transaction, TransactionType, TransactionStatus


class TransactionRepository(TransactionRepositoryInterface):
    def __init__(self, db: AsyncSession):
        self.db = db

    async def create_transaction(
        self,
        docno: str,
        from_account_id: Optional[int],
        to_account_id: Optional[int],
        amount: float,
        currency: str,
        transaction_type: str,
        status: str,
        direction: str,
        from_card_number: Optional[str] = None,
        to_card_number: Optional[str] = None,
        description: Optional[str] = None
    ) -> Transaction:
        transaction = Transaction(
            docno=docno,
            from_account_id=from_account_id,
            to_account_id=to_account_id,
            from_card_number=from_card_number,
            to_card_number=to_card_number,
            amount=Decimal(str(amount)),
            currency=currency,
            transaction_type=TransactionType(transaction_type),
            status=TransactionStatus(status),
            direction=direction,
            description=description
        )
        self.db.add(transaction)
        await self.db.flush()
        await self.db.refresh(transaction)
        return transaction

    async def get_transactions_by_account_id(self, account_id: int, limit: Optional[int] = None) -> List[Transaction]:
        query = select(Transaction).where(
            or_(
                Transaction.from_account_id == account_id,
                Transaction.to_account_id == account_id
            )
        ).order_by(Transaction.created_at.desc())
        
        if limit:
            query = query.limit(limit)
            
        result = await self.db.execute(query)
        return list(result.scalars().all())

    async def update_transaction_status(self, transaction_id: int, status: str) -> bool:
        result = await self.db.execute(
            select(Transaction).where(Transaction.id == transaction_id)
        )
        transaction = result.scalar_one_or_none()
        if transaction:
            transaction.status = TransactionStatus(status)
            await self.db.flush()
            return True
        return False

    async def get_transaction_by_id(self, transaction_id: int) -> Optional[Transaction]:
        result = await self.db.execute(
            select(Transaction).where(Transaction.id == transaction_id)
        )
        return result.scalar_one_or_none()
