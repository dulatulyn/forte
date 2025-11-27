from fastapi import APIRouter, HTTPException, Depends, status, Query, Header
from typing import List, Optional
from sqlalchemy.ext.asyncio import AsyncSession

from ..schemas.fraud_risk import (
    QueuedTransactionResponse, 
    FraudReviewRequest, 
    TransactionHistoryWithRisk,
    FraudRiskResponse
)
from ..repositories.fraud_risk import FraudRiskRepository
from ..repositories.transaction import TransactionRepository
from ..repositories.account import AccountRepository
from ..repositories.user import UserRepository
from ..models.fraud_risk import FraudRiskStatus
from ..core.Config import settings
from ..db.session import get_db

router = APIRouter()


async def verify_admin(x_admin_secret: str = Header(...)):
    if x_admin_secret != settings.MY_ADMIN_SECRET:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Invalid admin credentials"
        )
    return True


@router.get("/queued-transactions", response_model=List[QueuedTransactionResponse])
async def get_queued_transactions(
    limit: int = Query(50, ge=1, le=100),
    offset: int = Query(0, ge=0),
    admin_verified: bool = Depends(verify_admin),
    db: AsyncSession = Depends(get_db)
):
    fraud_repo = FraudRiskRepository(db)
    transaction_repo = TransactionRepository(db)
    account_repo = AccountRepository(db)
    user_repo = UserRepository(db)
    
    queued_risks = await fraud_repo.get_queued_risks(limit=limit, offset=offset)
    
    result = []
    for fraud_risk in queued_risks:
        transaction = await transaction_repo.get_transaction_by_id(fraud_risk.transaction_id)
        account = await account_repo.get_account_by_id(fraud_risk.account_id)
        user = await user_repo.get_user_by_id(fraud_risk.user_id)
        
        if transaction and account and user:
            result.append(QueuedTransactionResponse(
                fraud_risk=FraudRiskResponse.from_orm(fraud_risk),
                transaction={
                    "id": transaction.id,
                    "amount": float(transaction.amount),
                    "currency": transaction.currency,
                    "description": transaction.description,
                    "created_at": transaction.created_at.isoformat(),
                    "from_card_number": transaction.from_card_number,
                    "to_card_number": transaction.to_card_number
                },
                account={
                    "id": account.id,
                    "account_number": account.account_number,
                    "balance": float(account.balance)
                },
                user={
                    "id": user.id,
                    "email": user.email,
                    "first_name": user.first_name,
                    "last_name": user.last_name
                }
            ))
    
    return result


@router.post("/review-transaction/{fraud_risk_id}")
async def review_transaction(
    fraud_risk_id: int,
    review_request: FraudReviewRequest,
    admin_verified: bool = Depends(verify_admin),
    db: AsyncSession = Depends(get_db)
):
    fraud_repo = FraudRiskRepository(db)
    
    if review_request.action not in ["approve", "reject"]:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Action must be 'approve' or 'reject'"
        )
    
    status_value = FraudRiskStatus.APPROVED.value if review_request.action == "approve" else FraudRiskStatus.REJECTED.value
    
    fraud_risk = await fraud_repo.update_fraud_risk_status(
        fraud_risk_id=fraud_risk_id,
        status=status_value,
        admin_id=1,
        notes=review_request.notes
    )
    
    if not fraud_risk:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Fraud risk record not found"
        )
    
    await db.commit()
    
    return {"message": f"Transaction {review_request.action}d successfully"}


@router.get("/transaction-history/{user_id}", response_model=List[TransactionHistoryWithRisk])
async def get_user_transaction_history_with_risk(
    user_id: int,
    limit: int = Query(100, ge=1, le=500),
    admin_verified: bool = Depends(verify_admin),
    db: AsyncSession = Depends(get_db)
):
    fraud_repo = FraudRiskRepository(db)
    
    transaction_history = await fraud_repo.get_transaction_history_with_risk(
        user_id=user_id,
        limit=limit
    )
    
    result = []
    for row in transaction_history:
        result.append(TransactionHistoryWithRisk(
            transaction_id=row["transaction_id"],
            amount=row["amount"],
            currency=row["currency"],
            transaction_type=row["transaction_type"],
            status=row["status"],
            description=row["description"],
            created_at=row["created_at"],
            risk_score=row["risk_score"],
            probability_fraud=row["probability_fraud"],
            is_fraud=row["is_fraud"]
        ))
    
    return result


@router.get("/fraud-statistics")
async def get_fraud_statistics(
    admin_verified: bool = Depends(verify_admin),
    db: AsyncSession = Depends(get_db)
):
    query = """
    SELECT 
        status,
        COUNT(*) as count,
        AVG(risk_score) as avg_risk_score
    FROM fraud_risks 
    GROUP BY status
    """
    
    result = await db.execute(query)
    stats = {}
    
    for row in result.fetchall():
        stats[row[0]] = {
            "count": row[1],
            "avg_risk_score": float(row[2]) if row[2] else 0
        }
    
    return stats