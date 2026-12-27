from pydantic_settings import BaseSettings
from pathlib import Path
import os


class Settings(BaseSettings):
    DATABASE_URL: str = "postgresql://deepfake_user:deepfake_pass@localhost:5432/deepfake_db"
    SECRET_KEY: str = "honeyshell-deepfake-detection-secret-key-2024"
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60
    UPLOAD_DIR: str = "../uploads"
    REPORTS_DIR: str = "../reports"
    MAX_FILE_SIZE_MB: int = 50
    ENVIRONMENT: str = "development"
    APP_NAME: str = "AI Deepfake & Misinformation Detection System"
    APP_VERSION: str = "1.0.0"
    ORGANIZATION: str = "Honeyshell Technology Solutions Pvt. Ltd."

    class Config:
        env_file = ".env"
        extra = "ignore"


settings = Settings()

BASE_DIR = Path(__file__).resolve().parent.parent.parent.parent
UPLOAD_DIR = BASE_DIR / "uploads"
REPORTS_DIR = BASE_DIR / "reports"
MODELS_CACHE_DIR = BASE_DIR / "model_cache"

for d in [UPLOAD_DIR, REPORTS_DIR, MODELS_CACHE_DIR,
          UPLOAD_DIR / "images", UPLOAD_DIR / "videos",
          UPLOAD_DIR / "audio", UPLOAD_DIR / "text"]:
    d.mkdir(parents=True, exist_ok=True)
