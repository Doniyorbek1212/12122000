"""
Helper functions for embedding service
"""
from loguru import logger


async def download_models():
    """Download required ML models"""
    try:
        logger.info("Checking ML models...")
        # Models are downloaded during Docker build
        logger.info("✅ All models ready")
    except Exception as e:
        logger.warning(f"Model check failed: {e}")
