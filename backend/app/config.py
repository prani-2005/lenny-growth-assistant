from functools import lru_cache
from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):
    app_name: str = "The Lenny Growth Assistant"
    database_url: str = "postgresql+asyncpg://lenny:lenny@postgres:5432/lenny"
    llm_provider: str = "ollama"
    ollama_base_url: str = "http://ollama:11434"
    ollama_model: str = "qwen2.5:7b"
    embedding_model: str = "all-minilm"
    anthropic_api_key: str = ""
    anthropic_model: str = "claude-sonnet-4-5"
    retrieval_top_k: int = 5
    retrieval_min_score: float = 0.18
    demo_mode: bool = True
    cors_origins: str = "http://localhost:3000,http://localhost:5173"
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

@lru_cache
def get_settings(): return Settings()
