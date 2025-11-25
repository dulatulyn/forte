from typing import List
from datetime import datetime, timedelta
from dateutil.relativedelta import relativedelta
import secrets

from ..repositories.credit_card import CreditCardRepository
from ..repositories.account import AccountRepository
from ..models.credit_card import CreditCard


class CreditCardService:
    def __init__(self, card_repo: CreditCardRepository, account_repo: AccountRepository):
        self.card_repo = card_repo
        self.account_repo = account_repo

    async def create_credit_card(self, user_id: int, account_id: int, cardholder_name: str) -> CreditCard:
        existing_cards = await self.card_repo.get_cards_by_user_id(user_id)
        if existing_cards:
            raise ValueError("User already has a credit card")

        account = await self.account_repo.get_account_by_id(account_id)
        if not account:
            raise ValueError("Account not found")

        if account.user_id != user_id:
            raise ValueError("Account does not belong to user")

        card_number = self._generate_card_number()
        cvv = self._generate_cvv()
        expiry_date = self._calculate_expiry_date()

        card = await self.card_repo.create_credit_card(
            user_id=user_id,
            account_id=account_id,
            card_number=card_number,
            cvv=cvv,
            expiry_date=expiry_date,
            cardholder_name=cardholder_name
        )

        return card

    async def get_user_cards(self, user_id: int) -> List[CreditCard]:
        return await self.card_repo.get_cards_by_user_id(user_id)

    async def get_account_cards(self, account_id: int) -> List[CreditCard]:
        return await self.card_repo.get_cards_by_account_id(account_id)

    async def deactivate_card(self, card_id: int, user_id: int) -> bool:
        card = await self.card_repo.get_card_by_id(card_id)
        if not card:
            raise ValueError("Card not found")

        if card.user_id != user_id:
            raise ValueError("Card does not belong to user")

        return await self.card_repo.deactivate_card(card_id)

    def _generate_card_number(self) -> str:
        return f"4{secrets.randbelow(10 ** 15):015d}"

    def _generate_cvv(self) -> str:
        return f"{secrets.randbelow(1000):03d}"

    def _calculate_expiry_date(self):
        now = datetime.now()
        expiry = now + relativedelta(years=4)
        return expiry.date().replace(day=1)
