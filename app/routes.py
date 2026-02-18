from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from sqlalchemy import update
from decimal import Decimal
import json

from app.database import get_db
from app.redis_client import get_redis
from app import models, schemas

router = APIRouter(prefix="/api/v1/wallets")

@router.get("/balance/{user_id}")
async def get_balance(
    user_id: int, 
    asset_name: str = "GOLD_COINS",
    db: Session = Depends(get_db)
):
    """Get user balance for specific asset"""
    user = db.query(models.User).filter(models.User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    
    asset = db.query(models.Asset).filter(models.Asset.name == asset_name).first()
    if not asset:
        raise HTTPException(status_code=404, detail="Asset not found")
    
    wallet = db.query(models.Wallet).filter(
        models.Wallet.user_id == user_id,
        models.Wallet.asset_id == asset.id
    ).first()
    
    if not wallet:
        raise HTTPException(status_code=404, detail="Wallet not found")
    
    return {
        "user_id": user_id,
        "user_name": user.name,
        "asset_name": asset_name,
        "balance": float(wallet.balance)
    }

@router.post("/top-up")
async def top_up(
    request: schemas.TopUpRequest,
    db: Session = Depends(get_db),
    redis = Depends(get_redis)
):
    """User purchases credits (credits from system to user)"""

    exists = await redis.get(f"idem:{request.idempotency_key}")
    if exists:
        return json.loads(exists)
    
    try:
        asset = db.query(models.Asset).filter(models.Asset.name == request.asset_name).first()
        if not asset:
            raise HTTPException(status_code=404, detail="Asset not found")
        
        treasury_wallet = db.query(models.Wallet).filter(
            models.Wallet.user_id == 1,
            models.Wallet.asset_id == asset.id
        ).with_for_update().first()
        
        user_wallet = db.query(models.Wallet).filter(
            models.Wallet.user_id == request.user_id,
            models.Wallet.asset_id == asset.id
        ).with_for_update().first()
        
        if not treasury_wallet or not user_wallet:
            raise HTTPException(status_code=404, detail="Wallet not found")
        
        if treasury_wallet.balance < request.amount:
            raise HTTPException(status_code=400, detail="Treasury insufficient funds")
        
        treasury_wallet.balance -= request.amount
        treasury_wallet.version += 1
        
        user_wallet.balance += request.amount
        user_wallet.version += 1
        
        transaction = models.Transaction(
            idempotency_key=request.idempotency_key,
            user_id=request.user_id,
            asset_id=asset.id,
            amount=request.amount,
            type="TOP_UP"
        )
        db.add(transaction)
        
        db.commit()
        
        response = {
            "status": "success",
            "message": f"Added {request.amount} {request.asset_name} to user {request.user_id}",
            "transaction_id": transaction.id
        }
        
        await redis.setex(f"idem:{request.idempotency_key}", 86400, json.dumps(response))
        
        return response
        
    except HTTPException:
        db.rollback()
        raise
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=400, detail=str(e))

@router.post("/bonus")
async def bonus(
    request: schemas.BonusRequest,
    db: Session = Depends(get_db),
    redis = Depends(get_redis)
):
    """System gives free credits to user"""

    exists = await redis.get(f"idem:{request.idempotency_key}")
    if exists:
        return json.loads(exists)
    
    try:
        asset = db.query(models.Asset).filter(models.Asset.name == request.asset_name).first()
        if not asset:
            raise HTTPException(status_code=404, detail="Asset not found")
        
        treasury_wallet = db.query(models.Wallet).filter(
            models.Wallet.user_id == 1,
            models.Wallet.asset_id == asset.id
        ).with_for_update().first()
        
        user_wallet = db.query(models.Wallet).filter(
            models.Wallet.user_id == request.user_id,
            models.Wallet.asset_id == asset.id
        ).with_for_update().first()
        
        if not treasury_wallet or not user_wallet:
            raise HTTPException(status_code=404, detail="Wallet not found")
        
        treasury_wallet.balance -= request.amount
        treasury_wallet.version += 1
        
        user_wallet.balance += request.amount
        user_wallet.version += 1
        
        transaction = models.Transaction(
            idempotency_key=request.idempotency_key,
            user_id=request.user_id,
            asset_id=asset.id,
            amount=request.amount,
            type="BONUS"
        )
        db.add(transaction)
        
        db.commit()
        
        response = {
            "status": "success",
            "message": f"Added {request.amount} {request.asset_name} bonus to user {request.user_id}",
            "transaction_id": transaction.id
        }
        
        await redis.setex(f"idem:{request.idempotency_key}", 86400, json.dumps(response))
        return response
        
    except HTTPException:
        db.rollback()
        raise
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=400, detail=str(e))

@router.post("/spend")
async def spend(
    request: schemas.SpendRequest,
    db: Session = Depends(get_db),
    redis = Depends(get_redis)
):
    """User spends credits (user to system)"""

    exists = await redis.get(f"idem:{request.idempotency_key}")
    if exists:
        return json.loads(exists)
    
    try:
        asset = db.query(models.Asset).filter(models.Asset.name == request.asset_name).first()
        if not asset:
            raise HTTPException(status_code=404, detail="Asset not found")
        
        wallets = db.query(models.Wallet).filter(
            models.Wallet.user_id.in_([1, request.user_id]),
            models.Wallet.asset_id == asset.id
        ).order_by(models.Wallet.id).with_for_update().all()
        
        if len(wallets) != 2:
            raise HTTPException(status_code=404, detail="Wallet not found")
        
        user_wallet = next(w for w in wallets if w.user_id == request.user_id)
        treasury_wallet = next(w for w in wallets if w.user_id == 1)
        
        if user_wallet.balance < request.amount:
            raise HTTPException(status_code=400, detail="Insufficient balance")
        
        user_wallet.balance -= request.amount
        user_wallet.version += 1
        
        treasury_wallet.balance += request.amount
        treasury_wallet.version += 1
        
        transaction = models.Transaction(
            idempotency_key=request.idempotency_key,
            user_id=request.user_id,
            asset_id=asset.id,
            amount=request.amount,
            type="SPEND"
        )
        db.add(transaction)
        
        db.commit()
        
        response = {
            "status": "success",
            "message": f"User {request.user_id} spent {request.amount} {request.asset_name}",
            "transaction_id": transaction.id
        }
        
        await redis.setex(f"idem:{request.idempotency_key}", 86400, json.dumps(response))
        return response
        
    except HTTPException:
        db.rollback()
        raise
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=400, detail=str(e))
