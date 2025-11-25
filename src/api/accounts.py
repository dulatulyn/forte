from fastapi import APIRouter, HTTPException, Depends, status
from typing import List
from sqlalchemy.ext.asyncio import AsyncSession

from ..schemas.account import AccountResponse, CreateAccountRequest, DepositRequest
from ..schemas.transaction import TransactionResponse
from ..services.account import AccountService
from ..repositories.account import AccountRepository
from ..repositories.transaction import TransactionRepository
from ..auth.security import get_current_user_id
from ..db.session import get_db

router = APIRouter()


def get_account_service(db: AsyncSession = Depends(get_db)) -> AccountService:
    return AccountService(AccountRepository(db), TransactionRepository(db))


@router.get("/", response_model=List[AccountResponse])
async def get_user_accounts(
    current_user_id: int = Depends(get_current_user_id),
    account_service: AccountService = Depends(get_account_service)
):
    accounts = await account_service.get_user_accounts(current_user_id)
    return [
        AccountResponse(
            id=account.id,
            account_number=account.account_number,
            balance=account.balance,
            currency=account.currency,
            is_active=account.is_active,
            created_at=account.created_at
        )
        for account in accounts
    ]


@router.post("/", response_model=AccountResponse)
async def create_account(
    request: CreateAccountRequest,
    current_user_id: int = Depends(get_current_user_id),
    account_service: AccountService = Depends(get_account_service)
):
    try:
        account = await account_service.create_account(current_user_id)
        return AccountResponse(
            id=account.id,
            account_number=account.account_number,
            balance=account.balance,
            currency=account.currency,
            is_active=account.is_active,
            created_at=account.created_at
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Account creation error: {str(e)}"
        )


@router.post("/deposit", response_model=TransactionResponse)
async def deposit_money(
    request: DepositRequest,
    current_user_id: int = Depends(get_current_user_id),
    account_service: AccountService = Depends(get_account_service),
    db: AsyncSession = Depends(get_db)
):
    try:
        from ..repositories.credit_card import CreditCardRepository
        card_repo = CreditCardRepository(db)
        card = await card_repo.get_card_by_number(request.card_number)

        if not card or card.user_id != current_user_id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Access denied to this card"
            )

        transaction = await account_service.deposit_money(
            card_number=request.card_number,
            amount=request.amount,
            description=request.description
        )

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
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Deposit error: {str(e)}"
        )
