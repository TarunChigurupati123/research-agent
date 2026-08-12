"""Application configuration loaded from environment / .env."""
from __future__ import annotations

from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    # LLM (any OpenAI-compatible provider; defaults target Groq's free tier).
    # LLM_BASE_URL and LLM_API_KEY are read from the environment in
    # services/llm.py; they don't need to live here.
    llm_model: str = "llama-3.3-70b-versatile"
    llm_max_tokens: int = 4096

    # Search
    tavily_api_key: str = ""
    search_results_per_query: int = 3

    # Vector store.
    # Leave qdrant_url blank to run Qdrant *embedded* in a local folder
    # (no Docker, no server). Set qdrant_url only if using a remote Qdrant.
    qdrant_path: str = "./qdrant_local"
    qdrant_url: str = ""
    qdrant_api_key: str = ""
    qdrant_collection: str = "research_evidence"
    embedding_model: str = "BAAI/bge-small-en-v1.5"
    embedding_dim: int = 384

    # Agent behaviour
    max_iterations: int = 1
    min_corroboration: int = 2
    similarity_threshold: float = 0.78

    # API
    cors_origins: str = "http://localhost:5173"

    @property
    def cors_origin_list(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()
