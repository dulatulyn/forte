from typing import List, Optional
import httpx
from datetime import datetime
from decimal import Decimal

from ..models.transaction import Transaction
from ..core.Config import settings


class FraudDetectionRequest:
    def __init__(self, cst_dim_id: int, amount: float, transdatetime: str, direction: str):
        self.cst_dim_id = cst_dim_id
        self.amount = amount
        self.transdatetime = transdatetime
        self.direction = direction

    def to_dict(self):
        return {
            "cst_dim_id": self.cst_dim_id,
            "amount": self.amount,
            "transdatetime": self.transdatetime,
            "direction": self.direction
        }


class FraudDetectionResponse:
    def __init__(self, model_version: str, predictions: List[dict]):
        self.model_version = model_version
        self.predictions = predictions


class FraudPrediction:
    def __init__(self, transaction_id: int, probability_fraud: float, risk_score: int, 
                 top_factors: List[str], is_fraud: bool):
        self.transaction_id = transaction_id
        self.probability_fraud = probability_fraud
        self.risk_score = risk_score
        self.top_factors = top_factors
        self.is_fraud = is_fraud


class FraudDetectionService:
    FRAUD_API_URL = "http://135.220.73.7:8000/predict"
    HISTORY_LIMIT = 100

    @classmethod
    def _prepare_transaction_data(cls, transactions: List[Transaction]) -> List[FraudDetectionRequest]:
        fraud_requests = []
        for transaction in transactions:
            fraud_request = FraudDetectionRequest(
                cst_dim_id=transaction.from_account_id or 0,
                amount=float(transaction.amount),
                transdatetime=transaction.transdatetime.isoformat(),
                direction=transaction.direction
            )
            fraud_requests.append(fraud_request)
        return fraud_requests

    @classmethod
    async def check_fraud_risk(cls, transactions: List[Transaction]) -> Optional[FraudDetectionResponse]:
        try:
            fraud_data = cls._prepare_transaction_data(transactions[-cls.HISTORY_LIMIT:])
            
            payload = {
                "transactions": [req.to_dict() for req in fraud_data]
            }

            print(f"🔍 Sending fraud detection request to: {cls.FRAUD_API_URL}")
            print(f"📊 Payload: {payload}")

            async with httpx.AsyncClient(timeout=30.0) as client:
                response = await client.post(cls.FRAUD_API_URL, json=payload)
                response.raise_for_status()
                
                data = response.json()
                print(f"✅ Fraud API Response: {data}")
                
                return FraudDetectionResponse(
                    model_version=data.get("model_version", ""),
                    predictions=data.get("predictions", [])
                )
        except Exception as e:
            print(f"❌ Fraud API Error: {str(e)}")
            return None

    @classmethod
    def parse_prediction(cls, prediction_data: dict) -> FraudPrediction:
        return FraudPrediction(
            transaction_id=prediction_data.get("transaction_id", 0),
            probability_fraud=prediction_data.get("probability_fraud", 0.0),
            risk_score=int(prediction_data.get("risk_score", 0)),
            top_factors=prediction_data.get("top_factors", []),
            is_fraud=prediction_data.get("is_fraud", False)
        )

    @classmethod
    def is_high_risk(cls, risk_score: int) -> bool:
        return risk_score > 70

    @classmethod
    def should_auto_block(cls, risk_score: int) -> bool:
        return risk_score >= 99