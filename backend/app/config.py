"""Application settings loaded from environment variables."""

import os
from pathlib import Path
from pydantic_settings import BaseSettings, SettingsConfigDict


ROOT_DIR = Path(__file__).resolve().parents[2]
DEFAULT_DB_PATH = (ROOT_DIR / "returniq_demo.db").as_posix()


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=str(ROOT_DIR / ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_name: str = "ReturnIQ API"
    database_url: str = f"sqlite:///{DEFAULT_DB_PATH}"
    jwt_secret: str = "returniq-dev-secret-change-in-production-8b3d2f1a"
    jwt_algorithm: str = "HS256"
    jwt_expire_minutes: int = 480
    aws_region: str = "us-east-1"
    bedrock_model_id: str = ""
    s3_bucket: str = ""
    cors_origins: str = "http://localhost:5173,http://127.0.0.1:5173,http://localhost:8000,http://127.0.0.1:8000"
    evidence_dir: str = str(ROOT_DIR / "evidence_storage")

    @property
    def cors_origin_list(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]


settings = Settings()
os.makedirs(settings.evidence_dir, exist_ok=True)
