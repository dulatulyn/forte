from abc import ABC, abstractmethod
from typing import List, Optional, TypeVar, Generic
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import DeclarativeBase

T = TypeVar('T', bound=DeclarativeBase)


class BaseRepository(Generic[T]):
    def __init__(self, session: AsyncSession, model_class: type[T]):
        self.session = session
        self.model_class = model_class


class UserRepositoryInterface(ABC):
    @abstractmethod
    async def create_user(self, email: str, first_name: str, last_name: str, phone: str, hashed_password: str):
        pass

    @abstractmethod
    async def get_user_by_email(self, email: str):
        pass

    @abstractmethod
    async def get_user_by_id(self, user_id: int):
        pass


class AccountRepositoryInterface(ABC):
    @abstractmethod
    async def create_account(self, user_id: int, account_number: str):
        pass

    @abstractmethod
    async def get_account_by_id(self, account_id: int):
        pass

    @abstractmethod
    async def get_accounts_by_user_id(self, user_id: int):
        pass

    @abstractmethod
    async def update_balance(self, account_id: int, new_balance: float):
        pass

    @abstractmethod
    async def get_account_by_number(self, account_number: str):
        pass


class TransactionRepositoryInterface(ABC):
    @abstractmethod
    async def create_transaction(self, from_account_id: Optional[int], to_account_id: Optional[int],
                                 amount: float, currency: str, transaction_type: str, status: str,
                                 description: Optional[str]):
        pass

    @abstractmethod
    async def get_transactions_by_account_id(self, account_id: int):
        pass

    @abstractmethod
    async def update_transaction_status(self, transaction_id: int, status: str):
        pass
