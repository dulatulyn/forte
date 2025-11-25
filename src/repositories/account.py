from typing import List, Optional
from decimal import Decimal
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from .base import AccountRepositoryInterface
from ..models.account import Account


class AccountRepository(AccountRepositoryInterface):
    def __init__(self, db: AsyncSession):
        self.db = db

    async def create_account(self, user_id: int, account_number: str) -> Account:
        account = Account(
            user_id=user_id,
            account_number=account_number,
            balance=Decimal("0.00")
        )
        self.db.add(account)
        await self.db.flush()
        await self.db.refresh(account)
        return account

    async def get_account_by_id(self, account_id: int) -> Optional[Account]:
        result = await self.db.execute(
            select(Account).where(Account.id == account_id)
        )
        return result.scalar_one_or_none()

    async def get_accounts_by_user_id(self, user_id: int) -> List[Account]:
        result = await self.db.execute(
            select(Account).where(
                Account.user_id == user_id,
                Account.is_active == True
            )
        )
        return list(result.scalars().all())

    async def update_balance(self, account_id: int, new_balance: float) -> bool:
        account = await self.get_account_by_id(account_id)
        if account:
            account.balance = Decimal(str(new_balance))
            await self.db.flush()
            return True
        return False

    async def get_account_by_number(self, account_number: str) -> Optional[Account]:
        result = await self.db.execute(
            select(Account).where(
                Account.account_number == account_number,
                Account.is_active == True
            )
        )
        return result.scalar_one_or_none()
