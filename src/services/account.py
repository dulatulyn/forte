from typing import List
from decimal import Decimal
import secrets

from ..repositories.account import AccountRepository
from ..repositories.transaction import TransactionRepository
from ..models.account import Account
from ..models.transaction import Transaction, TransactionType, TransactionStatus


class AccountService:
    def __init__(self, account_repo: AccountRepository, transaction_repo: TransactionRepository):
        self.account_repo = account_repo
        self.transaction_repo = transaction_repo

    async def create_account(self, user_id: int) -> Account:
        account_number = self._generate_account_number()
        account = await self.account_repo.create_account(user_id, account_number)
        return account

    async def get_user_accounts(self, user_id: int) -> List[Account]:
        return await self.account_repo.get_accounts_by_user_id(user_id)

    async def deposit_money(self, card_number: str, amount: Decimal, description: str = "") -> Transaction:
        import hashlib
        from datetime import datetime
        from ..repositories.credit_card import CreditCardRepository
        from ..db.session import AsyncSessionLocal

        async with AsyncSessionLocal() as session:
            card_repo = CreditCardRepository(session)
            card = await card_repo.get_card_by_number(card_number)

            if not card:
                raise ValueError("Card not found")

            if not card.is_active:
                raise ValueError("Card is not active")

            account = await self.account_repo.get_account_by_id(card.account_id)
            if not account:
                raise ValueError("Account not found")

            if amount <= 0:
                raise ValueError("Amount must be greater than zero")

            timestamp = datetime.now().strftime("%Y%m%d%H%M%S")
            random_part = secrets.token_hex(4)
            docno = hashlib.md5(f"{timestamp}{random_part}".encode()).hexdigest()
            direction = hashlib.md5(f"{timestamp}deposit{random_part}".encode()).hexdigest()

            transaction = await self.transaction_repo.create_transaction(
                docno=docno,
                from_account_id=None,
                to_account_id=card.account_id,
                to_card_number=card_number,
                amount=float(amount),
                currency=account.currency,
                transaction_type=TransactionType.DEPOSIT.value,
                status=TransactionStatus.PENDING.value,
                direction=direction,
                description=description or "Card deposit"
            )

            try:
                new_balance = float(account.balance + amount)
                await self.account_repo.update_balance(card.account_id, new_balance)

                await self.transaction_repo.update_transaction_status(
                    transaction.id,
                    TransactionStatus.COMPLETED.value
                )
                transaction.status = TransactionStatus.COMPLETED

            except Exception as e:
                await self.transaction_repo.update_transaction_status(
                    transaction.id,
                    TransactionStatus.FAILED.value
                )
                transaction.status = TransactionStatus.FAILED
                raise ValueError(f"Deposit error: {str(e)}")

            return transaction

    def _generate_account_number(self) -> str:
        return f"40817810{secrets.randbelow(10 ** 12):012d}"
