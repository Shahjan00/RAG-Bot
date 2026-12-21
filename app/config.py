from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env")
    gemini_api_key: str = ""
    database_url: str = "sqlite:///./ragbot.db"
    secret_key: str = "change_this_to_a_long_random_key"
    token_expire_days: int = 7
    faiss_dir: str = "data/faiss"
    upload_dir: str = "data/uploads"
    embedding_model: str = "sentence-transformers/all-MiniLM-L6-v2"
    chat_model: str = "gemini-3.5-flash-lite"
    chunk_size: int = 500
    chunk_overlap: int = 50
    redis_url: str = "redis://localhost:6379/0"
    cors_origins: str = "http://localhost:3000,http://127.0.0.1:3000"
    public_base_url: str = ""

    def get_cors_list(self):
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]

    def get_faiss_path(self):
        return Path(self.faiss_dir)

    def get_upload_path(self):
        return Path(self.upload_dir)


settings = Settings()
settings.get_faiss_path().mkdir(parents=True, exist_ok=True)
settings.get_upload_path().mkdir(parents=True, exist_ok=True)