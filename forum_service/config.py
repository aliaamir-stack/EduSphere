from pydantic_settings import BaseSettings
from typing import Optional

class Settings(BaseSettings):
    # Database
    DATABASE_URL: str
    
    # JWT
    SECRET_KEY: str
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30
    
    # Auth Service
    AUTH_SERVICE_URL: str = "http://localhost:8000"
    
    # n8n Webhooks
    N8N_WEBHOOK_URL: Optional[str] = None
    
    # Service
    SERVICE_NAME: str = "forum-service"
    DEBUG: bool = False
    
    class Config:
        env_file = ".env"

settings = Settings()
