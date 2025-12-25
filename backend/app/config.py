"""
Configuration management for PDF Chat AI application
"""
import os
from typing import List, Optional
from pydantic_settings import BaseSettings
from functools import lru_cache


class Settings(BaseSettings):
    """Application settings"""
    
    # API Configuration
    API_V1_PREFIX: str = "/api/v1"
    API_TITLE: str = "PDF Chat AI API"
    API_VERSION: str = "1.0.0"
    API_DESCRIPTION: str = "Enterprise Document Intelligence Platform"
    DEBUG: bool = False
    
    # Security
    SECRET_KEY: str = "your-super-secret-key-change-this-in-production"
    JWT_ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30
    
    # CORS
    CORS_ORIGINS: List[str] = ["http://localhost:3000", "http://localhost:3001"]
    
    # Database
    DATABASE_URL: str = "postgresql://pdfai_user:pdfai_password@postgres:5432/pdfai_db"
    DB_POOL_SIZE: int = 20
    DB_MAX_OVERFLOW: int = 40
    
    # Redis
    REDIS_URL: str = "redis://redis:6379/0"
    REDIS_PASSWORD: Optional[str] = None
    CACHE_TTL: int = 3600
    CACHE_MAX_SIZE: int = 1000
    QUERY_CACHE_ENABLED: bool = True
    
    # RabbitMQ & Celery
    RABBITMQ_URL: str = "amqp://guest:guest@rabbitmq:5672"
    CELERY_BROKER_URL: str = "amqp://guest:guest@rabbitmq:5672"
    CELERY_RESULT_BACKEND: str = "redis://redis:6379/1"
    CELERY_WORKERS: int = 4
    CELERY_MAX_TASKS_PER_CHILD: int = 100
    CELERY_TASK_TIME_LIMIT: int = 3600
    
    # OpenAI
    OPENAI_API_KEY: str = ""
    OPENAI_MODEL: str = "gpt-4-turbo-preview"
    OPENAI_EMBEDDING_MODEL: str = "text-embedding-3-large"
    OPENAI_MAX_TOKENS: int = 4000
    OPENAI_TEMPERATURE: float = 0.7
    
    # Vector Database
    VECTOR_DB_TYPE: str = "faiss"  # faiss or pinecone
    FAISS_INDEX_PATH: str = "/data/faiss_indexes"
    PINECONE_API_KEY: Optional[str] = None
    PINECONE_ENVIRONMENT: str = "us-east-1"
    PINECONE_INDEX_NAME: str = "pdfai-documents"
    
    # OCR Configuration
    TESSERACT_PATH: str = "/usr/bin/tesseract"
    TESSERACT_LANG: str = "eng+uzb+rus"
    PADDLE_OCR_ENABLED: bool = True
    PADDLE_OCR_MODEL_DIR: str = "/models/paddle_ocr"
    PADDLE_OCR_LANG: str = "en"
    
    # File Upload
    MAX_FILE_SIZE: int = 104857600  # 100MB
    ALLOWED_EXTENSIONS: List[str] = ["pdf", "docx", "doc", "txt", "zip", "rar", "odt"]
    UPLOAD_DIR: str = "/data/uploads"
    PROCESSED_DIR: str = "/data/processed"
    
    # Rate Limiting
    RATE_LIMIT_PER_MINUTE: int = 60
    RATE_LIMIT_PER_HOUR: int = 1000
    
    # Monitoring
    PROMETHEUS_ENABLED: bool = True
    PROMETHEUS_PORT: int = 9090
    LOG_LEVEL: str = "INFO"
    SENTRY_DSN: Optional[str] = None
    
    # Model Configuration
    CHUNK_SIZE: int = 512
    CHUNK_OVERLAP: int = 50
    MAX_CHUNKS_PER_QUERY: int = 5
    SIMILARITY_THRESHOLD: float = 0.7
    RERANKING_ENABLED: bool = True
    RERANKING_TOP_K: int = 10
    EMBEDDING_DIMENSION: int = 1536
    
    # Self-Learning Configuration
    FEEDBACK_COLLECTION_ENABLED: bool = True
    ACCURACY_THRESHOLD: float = 0.85
    AUTO_RETRAIN_ENABLED: bool = False
    FINE_TUNE_INTERVAL_HOURS: int = 168
    
    # Performance
    MAX_CONCURRENT_REQUESTS: int = 100
    ASYNC_MODE: bool = True
    
    # WebSocket
    WS_HEARTBEAT_INTERVAL: int = 30
    WS_MESSAGE_QUEUE_SIZE: int = 100
    
    # Batch Processing
    BATCH_SIZE: int = 10
    BATCH_TIMEOUT: int = 300
    
    # Document Processing
    MAX_PAGES_PER_DOCUMENT: int = 1000
    OCR_DPI: int = 300
    OCR_TIMEOUT: int = 30
    
    # Semantic Search
    VECTOR_SEARCH_TOP_K: int = 20
    KEYWORD_SEARCH_TOP_K: int = 10
    HYBRID_SEARCH_ALPHA: float = 0.5  # Balance between semantic and keyword
    
    # Long Document Processing
    SUMMARY_MAX_LENGTH: int = 500
    SUMMARY_MIN_LENGTH: int = 100
    CONTEXT_COMPRESSION_RATIO: float = 0.3
    
    # Self-Healing
    MAX_RETRY_ATTEMPTS: int = 3
    RETRY_DELAY_SECONDS: int = 5
    ERROR_ANALYSIS_ENABLED: bool = True
    
    class Config:
        env_file = ".env"
        case_sensitive = True


@lru_cache()
def get_settings() -> Settings:
    """Get cached settings instance"""
    return Settings()


# Create settings instance
settings = get_settings()
