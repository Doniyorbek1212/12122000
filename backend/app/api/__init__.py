"""
API Router Configuration
"""
from fastapi import APIRouter
from app.api import documents, chat, health

router = APIRouter()

# Include all route modules
router.include_router(documents.router, prefix="/documents", tags=["Documents"])
router.include_router(chat.router, prefix="/chat", tags=["Chat"])
router.include_router(health.router, prefix="/health", tags=["Health"])
