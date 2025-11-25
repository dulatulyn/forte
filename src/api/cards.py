from fastapi import APIRouter, HTTPException, Depends, status
from typing import List
from sqlalchemy.ext.asyncio import AsyncSession

from ..schemas.credit_card import CreateCreditCardRequest, CreditCardResponse
from ..services.credit_card import CreditCardService
from ..repositories.credit_card import CreditCardRepository
from ..repositories.account import AccountRepository
from ..repositories.user import UserRepository
from ..auth.security import get_current_user_id
from ..db.session import get_db

router = APIRouter()


def get_card_service(db: AsyncSession = Depends(get_db)) -> CreditCardService:
    return CreditCardService(CreditCardRepository(db), AccountRepository(db))


@router.post("/", response_model=CreditCardResponse)
async def create_credit_card(
    request: CreateCreditCardRequest,
    current_user_id: int = Depends(get_current_user_id),
    card_service: CreditCardService = Depends(get_card_service),
    db: AsyncSession = Depends(get_db)
):
    try:
        user_repo = UserRepository(db)
        user = await user_repo.get_user_by_id(current_user_id)
        if not user:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="User not found"
            )

        account_id = request.account_id
        if not account_id:
            account_repo = AccountRepository(db)
            accounts = await account_repo.get_accounts_by_user_id(current_user_id)
            if not accounts:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="No accounts found. Create an account first."
                )
            account_id = accounts[0].id
        else:
            account_repo = AccountRepository(db)
            account = await account_repo.get_account_by_id(account_id)
            if not account or account.user_id != current_user_id:
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail="Access denied to this account"
                )

        cardholder_name = f"{user.first_name.upper()} {user.last_name.upper()}"

        card = await card_service.create_credit_card(
            user_id=current_user_id,
            account_id=account_id,
            cardholder_name=cardholder_name
        )

        return CreditCardResponse(
            id=card.id,
            user_id=card.user_id,
            account_id=card.account_id,
            card_number=card.card_number,
            cvv=card.cvv,
            expiry_date=card.expiry_date,
            cardholder_name=card.cardholder_name,
            is_active=card.is_active,
            created_at=card.created_at
        )

    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )


@router.get("/", response_model=List[CreditCardResponse])
async def get_user_cards(
    current_user_id: int = Depends(get_current_user_id),
    card_service: CreditCardService = Depends(get_card_service)
):
    cards = await card_service.get_user_cards(current_user_id)
    return [
        CreditCardResponse(
            id=card.id,
            user_id=card.user_id,
            account_id=card.account_id,
            card_number=card.card_number,
            cvv=card.cvv,
            expiry_date=card.expiry_date,
            cardholder_name=card.cardholder_name,
            is_active=card.is_active,
            created_at=card.created_at
        )
        for card in cards
    ]


@router.delete("/{card_id}")
async def deactivate_card(
    card_id: int,
    current_user_id: int = Depends(get_current_user_id),
    card_service: CreditCardService = Depends(get_card_service)
):
    try:
        success = await card_service.deactivate_card(card_id, current_user_id)
        if success:
            return {"message": "Card deactivated successfully"}
        else:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Failed to deactivate card"
            )
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )


@router.get("/account/{account_id}", response_model=List[CreditCardResponse])
async def get_account_cards(
    account_id: int,
    current_user_id: int = Depends(get_current_user_id),
    card_service: CreditCardService = Depends(get_card_service),
    db: AsyncSession = Depends(get_db)
):
    account_repo = AccountRepository(db)
    account = await account_repo.get_account_by_id(account_id)

    if not account or account.user_id != current_user_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied to this account"
        )

    cards = await card_service.get_account_cards(account_id)
    return [
        CreditCardResponse(
            id=card.id,
            user_id=card.user_id,
            account_id=card.account_id,
            card_number=card.card_number,
            cvv=card.cvv,
            expiry_date=card.expiry_date,
            cardholder_name=card.cardholder_name,
            is_active=card.is_active,
            created_at=card.created_at
        )
        for card in cards
    ]
