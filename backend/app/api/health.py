"""
Health check endpoints
"""
from fastapi import APIRouter

router = APIRouter()

@router.get("/ping")
async def ping():
    """Simple ping endpoint"""
    return {"status": "ok", "message": "pong"}
