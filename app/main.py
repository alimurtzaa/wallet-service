from fastapi import FastAPI
from contextlib import asynccontextmanager
import logging

from app.routes import router
from app.redis_client import redis_client

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("Starting up...")
    await redis_client.connect()
    logger.info("Connected to Redis")
    yield
    logger.info("Shutting down...")
    await redis_client.close()

app = FastAPI(
    title="Wallet Service",
    description="Simple wallet service for gaming platform",
    version="1.0.0",
    lifespan=lifespan
)

app.include_router(router)

@app.get("/")
async def root():
    return {
        "message": "Wallet Service",
        "endpoints": [
            "GET /health",
            "GET /api/v1/wallets/balance/{user_id}?asset_name=GOLD_COINS",
            "POST /api/v1/wallets/top-up",
            "POST /api/v1/wallets/bonus",
            "POST /api/v1/wallets/spend"
        ]
    }

@app.get("/health")
async def health():
    return {"status": "healthy"}
