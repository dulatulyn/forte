from fastapi import APIRouter, HTTPException, Depends, status
from typing import List
from sqlalchemy.ext.asyncio import AsyncSession

from ..schemas.transaction import TransferRequest, TransactionResponse
from ..schemas.admin import CardTransferRequest
from ..services.transaction import TransactionService
from ..repositories.account import AccountRepository
from ..repositories.transaction import TransactionRepository
from ..auth.security import get_current_user_id
from ..db.session import get_db

router = APIRouter()


def get_transaction_service(db: AsyncSession = Depends(get_db)) -> TransactionService:
    from ..repositories.credit_card import CreditCardRepository
    from ..repositories.fraud_risk import FraudRiskRepository
    return TransactionService(TransactionRepository(db), AccountRepository(db), CreditCardRepository(db), FraudRiskRepository(db))


@router.post("/transfer", response_model=TransactionResponse)
async def transfer_money(
    request: TransferRequest,
    current_user_id: int = Depends(get_current_user_id),
    transaction_service: TransactionService = Depends(get_transaction_service),
    db: AsyncSession = Depends(get_db)
):
    try:
        from ..repositories.credit_card import CreditCardRepository
        from ..repositories.admin import AdminRepository

        card_repo = CreditCardRepository(db)
        admin_repo = AdminRepository(db)

        is_blocked = await admin_repo.is_user_blocked(current_user_id)
        if is_blocked:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Your account is blocked. Please contact support."
            )

        from_card = await card_repo.get_card_by_number(request.from_card_number)

        if not from_card or from_card.user_id != current_user_id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Access denied to this card"
            )

        transaction = await transaction_service.transfer_by_card(
            from_card_number=request.from_card_number,
            to_card_number=request.to_card_number,
            amount=request.amount,
            description=request.description
        )

        from ..utils.audit import AuditService
        await AuditService.log(
            db=db,
            action="TRANSFER",
            entity_type="transaction",
            entity_id=transaction.id,
            user_id=current_user_id,
            details={
                "docno": transaction.docno,
                "amount": float(transaction.amount),
                "from_card": request.from_card_number[-4:],
                "to_card": request.to_card_number[-4:]
            }
        )
        await db.commit()

        return TransactionResponse(
            id=transaction.id,
            from_account_id=transaction.from_account_id,
            to_account_id=transaction.to_account_id,
            amount=transaction.amount,
            currency=transaction.currency,
            transaction_type=transaction.transaction_type.value,
            status=transaction.status.value,
            description=transaction.description,
            created_at=transaction.created_at
        )

    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )


@router.post("/test-fraud")
async def test_fraud_detection(
    current_user_id: int = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db)
):
    from ..services.fraud_detection import FraudDetectionService
    from ..models.transaction import Transaction, TransactionType, TransactionStatus
    from datetime import datetime
    
    test_transaction = Transaction(
        id=999,
        from_account_id=1,
        amount=100.0,
        transaction_type=TransactionType.TRANSFER,
        status=TransactionStatus.COMPLETED,
        direction="outgoing",
        transdatetime=datetime.utcnow()
    )
    
    result = await FraudDetectionService.check_fraud_risk([test_transaction])
    return {"fraud_api_result": result.model_version if result else None}


@router.get("/history", response_model=List[TransactionResponse])
async def get_transaction_history(
    current_user_id: int = Depends(get_current_user_id),
    transaction_service: TransactionService = Depends(get_transaction_service),
    db: AsyncSession = Depends(get_db)
):
    account_repo = AccountRepository(db)
    accounts = await account_repo.get_accounts_by_user_id(current_user_id)

    if not accounts:
        return []

    all_transactions = []
    for account in accounts:
        transactions = await transaction_service.get_account_history(account.id)
        all_transactions.extend(transactions)

    all_transactions.sort(key=lambda x: x.created_at, reverse=True)

    return [
        TransactionResponse(
            id=transaction.id,
            from_account_id=transaction.from_account_id,
            to_account_id=transaction.to_account_id,
            amount=transaction.amount,
            currency=transaction.currency,
            transaction_type=transaction.transaction_type.value,
            status=transaction.status.value,
            description=transaction.description,
            created_at=transaction.created_at
        )
        for transaction in all_transactions
    ]


@router.post("/transfer-by-card", response_model=TransactionResponse)
async def transfer_by_card(
    request: CardTransferRequest,
    current_user_id: int = Depends(get_current_user_id),
    transaction_service: TransactionService = Depends(get_transaction_service),
    db: AsyncSession = Depends(get_db)
):
    try:
        from ..repositories.credit_card import CreditCardRepository
        from ..repositories.admin import AdminRepository

        card_repo = CreditCardRepository(db)
        admin_repo = AdminRepository(db)

        is_blocked = await admin_repo.is_user_blocked(current_user_id)
        if is_blocked:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Your account is blocked. Please contact support."
            )

        from_card = await card_repo.get_card_by_number(request.from_card_number)

        if not from_card or from_card.user_id != current_user_id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Access denied to this card"
            )

        transaction = await transaction_service.transfer_by_card(
            from_card_number=request.from_card_number,
            to_card_number=request.to_card_number,
            amount=request.amount,
            description=request.description
        )

        from ..utils.audit import AuditService
        await AuditService.log(
            db=db,
            action="TRANSFER_BY_CARD",
            entity_type="transaction",
            entity_id=transaction.id,
            user_id=current_user_id,
            details={
                "docno": transaction.docno,
                "amount": float(transaction.amount),
                "from_card": request.from_card_number[-4:],
                "to_card": request.to_card_number[-4:]
            }
        )
        await db.commit()

        return TransactionResponse(
            id=transaction.id,
            from_account_id=transaction.from_account_id,
            to_account_id=transaction.to_account_id,
            amount=transaction.amount,
            currency=transaction.currency,
            transaction_type=transaction.transaction_type.value,
            status=transaction.status.value,
            description=transaction.description,
            created_at=transaction.created_at
        )

    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )
