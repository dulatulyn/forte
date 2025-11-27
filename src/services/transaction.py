from typing import List, Optional
from decimal import Decimal
import hashlib
import secrets
from datetime import datetime

from ..repositories.account import AccountRepository
from ..repositories.transaction import TransactionRepository
from ..repositories.credit_card import CreditCardRepository
from ..repositories.fraud_risk import FraudRiskRepository
from ..models.transaction import Transaction, TransactionType, TransactionStatus
from ..models.fraud_risk import FraudRiskStatus
from .fraud_detection import FraudDetectionService


class TransactionService:
    def __init__(self, transaction_repo: TransactionRepository, account_repo: AccountRepository, card_repo: CreditCardRepository, fraud_repo: Optional[FraudRiskRepository] = None):
        self.transaction_repo = transaction_repo
        self.account_repo = account_repo
        self.card_repo = card_repo
        self.fraud_repo = fraud_repo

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

        if self.fraud_repo:
            from_card = await self.card_repo.get_card_by_number(from_card_number)
            if from_card and from_card.user_id:
                await self.fraud_repo.session.flush()
                fraud_result = await self._perform_fraud_check(transaction, from_card.user_id)
                if fraud_result and fraud_result.get("auto_blocked"):
                    await self.transaction_repo.update_transaction_status(
                        transaction.id,
                        TransactionStatus.FAILED.value
                    )
                    transaction.status = TransactionStatus.FAILED
                    raise ValueError("Transaction blocked due to high fraud risk. Account has been automatically blocked.")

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

        if self.fraud_repo and from_account.user_id:
            await self.fraud_repo.session.flush()
            fraud_result = await self._perform_fraud_check(transaction, from_account.user_id)
            if fraud_result and fraud_result.get("auto_blocked"):
                await self.transaction_repo.update_transaction_status(
                    transaction.id,
                    TransactionStatus.FAILED.value
                )
                transaction.status = TransactionStatus.FAILED
                raise ValueError("Transaction blocked due to high fraud risk. Account has been automatically blocked.")

        return transaction

    async def get_account_history(self, account_id: int) -> List[Transaction]:
        return await self.transaction_repo.get_transactions_by_account_id(account_id)

    async def _perform_fraud_check(self, transaction: Transaction, user_id: int) -> Optional[dict]:
        if not self.fraud_repo:
            print("⚠️ No fraud_repo available for fraud check")
            return None
        
        try:
            print(f"🔍 Starting fraud check for transaction {transaction.id}, user {user_id}")
            transactions = await self.transaction_repo.get_transactions_by_account_id(
                transaction.from_account_id, 
                limit=FraudDetectionService.HISTORY_LIMIT
            )
            transactions.append(transaction)
            print(f"📋 Found {len(transactions)} transactions for analysis")
            
            fraud_response = await FraudDetectionService.check_fraud_risk(transactions)
            if not fraud_response or not fraud_response.predictions:
                print("❌ No fraud response or predictions received")
                return None
            
            current_transaction_prediction = fraud_response.predictions[-1]
            prediction = FraudDetectionService.parse_prediction(current_transaction_prediction)
            print(f"📊 Current transaction risk score: {prediction.risk_score} (threshold: >70 for queue, >=99 for block)")
            
            if FraudDetectionService.should_auto_block(prediction.risk_score):
                status = FraudRiskStatus.AUTO_BLOCKED.value
                await self._auto_block_user(user_id, prediction.risk_score)
            elif FraudDetectionService.is_high_risk(prediction.risk_score):
                status = FraudRiskStatus.QUEUED.value
            else:
                status = FraudRiskStatus.AUTO_APPROVED.value
            
            fraud_risk = await self.fraud_repo.create_fraud_risk(
                transaction_id=transaction.id,
                account_id=transaction.from_account_id,
                user_id=user_id,
                model_version=fraud_response.model_version,
                probability_fraud=prediction.probability_fraud,
                risk_score=prediction.risk_score,
                top_factors=prediction.top_factors,
                is_fraud=prediction.is_fraud,
                status=status
            )
            
            return {
                "fraud_risk": fraud_risk,
                "is_high_risk": FraudDetectionService.is_high_risk(prediction.risk_score),
                "auto_blocked": FraudDetectionService.should_auto_block(prediction.risk_score)
            }
            
        except Exception as e:
            return None

    async def _auto_block_user(self, user_id: int, risk_score: int):
        try:
            from ..repositories.admin import AdminRepository
            import secrets
            
            admin_repo = AdminRepository(self.fraud_repo.session)
            block_id = secrets.token_hex(8)
            
            await admin_repo.create_block(
                block_id=block_id,
                user_id=user_id,
                reason=f"Automatic fraud detection block - Risk score: {risk_score}%",
                admin_notes=f"Auto-blocked due to high fraud risk score of {risk_score}%"
            )
        except Exception as e:
            pass
