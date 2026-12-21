from pathlib import Path
from secrets import token_urlsafe

from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env")
    gemini_api_key: str = ""
    database_url: str = "sqlite:///./ragbot.db"
    secret_key: str = ""
    token_expire_days: int = 7
    faiss_dir: str = "data/faiss"
    upload_dir: str = "data/uploads"
    embedding_model: str = "sentence-transformers/all-MiniLM-L6-v2"
    chat_model: str = "gemini-3.5-flash-lite"
    chunk_size: int = 500
    chunk_overlap: int = 50
    redis_url: str = ""
    cors_origins: str = "http://localhost:3000,http://127.0.0.1:3000"
    public_base_url: str = ""

    @field_validator("secret_key")
    @classmethod
    def signing_key(cls, value):
        # Older example files shipped a shared placeholder. Never sign with it.
        if not value.strip() or value.startswith("change_this"):
            return token_urlsafe(48)
        return value

    def get_cors_list(self):
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]

    def get_faiss_path(self):
        return Path(self.faiss_dir)

    def get_upload_path(self):
        return Path(self.upload_dir)


settings = Settings()
settings.get_faiss_path().mkdir(parents=True, exist_ok=True)
settings.get_upload_path().mkdir(parents=True, exist_ok=True)