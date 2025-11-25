from typing import List, Optional
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from ..models.credit_card import CreditCard


class CreditCardRepository:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def create_credit_card(
        self,
        user_id: int,
        account_id: int,
        card_number: str,
        cvv: str,
        expiry_date,
        cardholder_name: str
    ) -> CreditCard:
        card = CreditCard(
            user_id=user_id,
            account_id=account_id,
            card_number=card_number,
            cvv=cvv,
            expiry_date=expiry_date,
            cardholder_name=cardholder_name
        )
        self.db.add(card)
        await self.db.flush()
        await self.db.refresh(card)
        return card

    async def get_card_by_id(self, card_id: int) -> Optional[CreditCard]:
        result = await self.db.execute(
            select(CreditCard).where(CreditCard.id == card_id)
        )
        return result.scalar_one_or_none()

    async def get_cards_by_user_id(self, user_id: int) -> List[CreditCard]:
        result = await self.db.execute(
            select(CreditCard).where(
                CreditCard.user_id == user_id,
                CreditCard.is_active == True
            )
        )
        return list(result.scalars().all())

    async def get_cards_by_account_id(self, account_id: int) -> List[CreditCard]:
        result = await self.db.execute(
            select(CreditCard).where(
                CreditCard.account_id == account_id,
                CreditCard.is_active == True
            )
        )
        return list(result.scalars().all())

    async def get_card_by_number(self, card_number: str) -> Optional[CreditCard]:
        result = await self.db.execute(
            select(CreditCard).where(
                CreditCard.card_number == card_number,
                CreditCard.is_active == True
            )
        )
        return result.scalar_one_or_none()

    async def deactivate_card(self, card_id: int) -> bool:
        card = await self.get_card_by_id(card_id)
        if card:
            card.is_active = False
            await self.db.flush()
            return True
        return False
