from pydantic import BaseModel, Field
from decimal import Decimal

class TopUpRequest(BaseModel):
    user_id: int
    asset_name: str
    amount: Decimal = Field(gt=0)
    idempotency_key: str

class BonusRequest(BaseModel):
    user_id: int
    asset_name: str
    amount: Decimal = Field(gt=0)
    idempotency_key: str

class SpendRequest(BaseModel):
    user_id: int
    asset_name: str
    amount: Decimal = Field(gt=0)
    idempotency_key: str