"""
Helper functions for vector indexing
"""
from loguru import logger


async def initialize_vector_db():
    """Initialize vector database"""
    try:
        logger.info("Initializing vector database...")
        # FAISS indexes are created on-demand when documents are uploaded
        logger.info("✅ Vector database ready")
    except Exception as e:
        logger.warning(f"Vector DB init warning: {e}")
