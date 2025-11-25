from typing import List
from decimal import Decimal
import hashlib
import secrets
from datetime import datetime

from ..repositories.account import AccountRepository
from ..repositories.transaction import TransactionRepository
from ..repositories.credit_card import CreditCardRepository
from ..models.transaction import Transaction, TransactionType, TransactionStatus


class TransactionService:
    def __init__(self, transaction_repo: TransactionRepository, account_repo: AccountRepository, card_repo: CreditCardRepository):
        self.transaction_repo = transaction_repo
        self.account_repo = account_repo
        self.card_repo = card_repo

    def _generate_docno(self) -> str:
        timestamp = datetime.now().strftime("%Y%m%d%H%M%S")
        random_part = secrets.token_hex(4)
        return hashlib.md5(f"{timestamp}{random_part}".encode()).hexdigest()

    async def transfer_by_card(
        self,
        from_card_number: str,
        to_card_number: str,
        amount: Decimal,
        description: str = ""
    ) -> Transaction:
        from_card = await self.card_repo.get_card_by_number(from_card_number)
        to_card = await self.card_repo.get_card_by_number(to_card_number)

        if not from_card or not to_card:
            raise ValueError("Card not found")

        if not from_card.is_active or not to_card.is_active:
            raise ValueError("Card is not active")

        from_account = await self.account_repo.get_account_by_id(from_card.account_id)
        to_account = await self.account_repo.get_account_by_id(to_card.account_id)

        if from_account.balance < amount:
            raise ValueError("Insufficient funds")

        docno = self._generate_docno()
        direction = self._generate_docno()

        transaction = await self.transaction_repo.create_transaction(
            docno=docno,
            from_account_id=from_account.id,
            to_account_id=to_account.id,
            from_card_number=from_card_number,
            to_card_number=to_card_number,
            amount=float(amount),
            currency=from_account.currency,
            transaction_type=TransactionType.TRANSFER.value,
            status=TransactionStatus.PENDING.value,
            direction=direction,
            description=description
        )

        try:
            await self.account_repo.update_balance(
                from_account.id,
                float(from_account.balance - amount)
            )
            await self.account_repo.update_balance(
                to_account.id,
                float(to_account.balance + amount)
            )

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
            raise ValueError(f"Transfer error: {str(e)}")

        return transaction

    async def transfer_money(
        self,
        from_account_id: int,
        to_account_number: str,
        amount: Decimal,
        description: str = ""
    ) -> Transaction:
        from_account = await self.account_repo.get_account_by_id(from_account_id)
        to_account = await self.account_repo.get_account_by_number(to_account_number)

        if not from_account or not to_account:
            raise ValueError("Account not found")

        if from_account.balance < amount:
            raise ValueError("Insufficient funds")

        transaction = await self.transaction_repo.create_transaction(
            from_account_id=from_account_id,
            to_account_id=to_account.id,
            amount=float(amount),
            currency=from_account.currency,
            transaction_type=TransactionType.TRANSFER.value,
            status=TransactionStatus.PENDING.value,
            description=description
        )

        try:
            await self.account_repo.update_balance(
                from_account_id,
                float(from_account.balance - amount)
            )
            await self.account_repo.update_balance(
                to_account.id,
                float(to_account.balance + amount)
            )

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
            raise ValueError(f"Transfer error: {str(e)}")

        return transaction

    async def get_account_history(self, account_id: int) -> List[Transaction]:
        return await self.transaction_repo.get_transactions_by_account_id(account_id)
