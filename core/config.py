from pydantic_settings import BaseSettings
from typing import Optional

class Settings(BaseSettings):
    PROJECT_NAME: str = "Praça Digital"
    VERSION: str = "1.0.0"
    API_V1_STR: str = "/api/v1"
    
    # Database
    DATABASE_URL: str
        
    # Security
    SECRET_KEY: str
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60 * 24 * 7 # 7 dias
    REFRESH_TOKEN_EXPIRE_MINUTES: int = 60 * 24 * 30 # 30 dias
    VERIFICATION_CODE_EXPIRE_MINUTES: int = 15
    SMSHUB_AUTH_ID: Optional[str] 
    SMSHUB_SECRET_KEY: Optional[str]
    
    # Email SMTP 
    SMTP_HOST: str 
    SMTP_PORT: int 
    SMTP_USER: Optional[str] 
    SMTP_PASSWORD: Optional[str] 
    EMAILS_FROM_EMAIL: Optional[str] 
    EMAILS_FROM_NAME: str 
    
    # Backblaze B2 Storage
    B2_KEY_ID: Optional[str]
    B2_APPLICATION_KEY: Optional[str] 
    B2_BUCKET_NAME: Optional[str] 
    B2_ENDPOINT: str
    
    # Live Server (Node.js)
    LIVE_SERVER_URL: str = "https://187.127.78.82:3333"
    # LIVE_SERVER_URL: str = "http://192.168.0.158:3333"
    
    # Google OAuth
    GOOGLE_CLIENT_ID: Optional[str] = None
    APPY_PAY_CLIENT_ID: Optional[str] = None
    APPY_PAY_SECRET_KEY: Optional[str] = None
    APPY_PAY_API_URL: Optional[str] = None
  
    class Config:
        env_file = ".env"
        case_sensitive = True
        extra = "ignore"

settings = Settings()
