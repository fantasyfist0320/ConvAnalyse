from pydantic_settings import BaseSettings
from typing import List
import os

class Settings(BaseSettings):
    # Application Settings
    APP_NAME: str = "ConvAnalyze"
    APP_VERSION: str = "2.0.0"
    DEBUG: bool = True
    SECRET_KEY: str = "dev-secret-key-change-in-production"
    
    # Database Settings
    DATABASE_URL: str = "sqlite:///./conversations.db"
    # For PostgreSQL with pgvector: postgresql://user:password@localhost/convoanalyse
    
    # Redis Settings (for Celery and caching)
    REDIS_URL: str = "redis://localhost:6379/0"
    CELERY_BROKER_URL: str = "redis://localhost:6379/0"
    CELERY_RESULT_BACKEND: str = "redis://localhost:6379/0"
    
    # LLM API Keys
    OPENAI_API_KEY: str = ""
    ANTHROPIC_API_KEY: str = ""
    HUGGINGFACE_API_KEY: str = ""
    GOOGLE_API_KEY: str = ""
    DEEPGRAM_API_KEY: str = ""
    CARTESIA_API_KEY: str = ""
    VOICE_LLM_PROVIDER: str = "openai"
    VOICE_LLM_MODEL: str = "gpt-4o"
    VOICE_TTS_VOICE_ID: str = "a0e99841-438c-4a64-b679-ae501e7d6091"
    VOICE_ENABLED: bool = False
    
    # AWS Settings (for SageMaker)
    AWS_ACCESS_KEY_ID: str = ""
    AWS_SECRET_ACCESS_KEY: str = ""
    AWS_REGION: str = "us-east-1"
    AWS_S3_BUCKET: str = ""
    
    # Authentication
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30
    REFRESH_TOKEN_EXPIRE_MINUTES: int = 10080  # 7 days
    ALGORITHM: str = "HS256"
    
    # CORS Settings
    ALLOWED_ORIGINS: List[str] = [
        "http://localhost:3000",
        "http://localhost:8000",
        "http://127.0.0.1:8000"
    ]
    
    # NLP Settings
    DEFAULT_LLM_MODEL: str = "gpt-3.5-turbo"
    DEFAULT_EMBEDDING_MODEL: str = "sentence-transformers/all-MiniLM-L6-v2"
    MAX_TOKENS: int = 2000
    TEMPERATURE: float = 0.3
    
    # Sentiment Analysis Models
    SENTIMENT_MODEL: str = "distilbert-base-uncased-finetuned-sst-2-english"
    
    # Topic Modeling Settings
    MIN_TOPIC_SIZE: int = 3
    NR_TOPICS: str = "auto"
    
    # Agent Performance Thresholds
    MIN_QUALITY_SCORE: float = 0.6
    MIN_RESPONSE_TIME: int = 300  # seconds
    
    # File Upload Settings
    MAX_UPLOAD_SIZE: int = 10 * 1024 * 1024  # 10MB
    ALLOWED_EXTENSIONS: List[str] = [".txt", ".csv", ".json", ".mp3", ".wav"]
    
    # Logging
    LOG_LEVEL: str = "INFO"
    LOG_FILE: str = "logs/convoanalyse.log"
    
    class Config:
        env_file = ".env"
        case_sensitive = True
        extra = "allow"

settings = Settings()
