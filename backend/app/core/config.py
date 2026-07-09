from pydantic_settings import BaseSettings, SettingsConfigDict
from typing import Optional
import os

class Settings(BaseSettings):
    # --- Basic Application Config ---
    APP_NAME: str = "Toeic Bird API"
    APP_ENV: str = "dev"  # Options: 'dev', 'prod'
    FASTAPI_LOG_LEVEL: str = "info"

    # --- Supabase Config ---
    SUPABASE_URL: str = ""
    SUPABASE_KEY: str = ""
    SUPABASE_BUCKET_USER_UPLOADS: str = "user-uploads"
    SUPABASE_BUCKET_SYSTEM_SOURCES: str = "system-sources"

    # --- LLM Configuration ---
    # Default to ollama for local dev
    LLM_PROVIDER: str = "ollama" # Options: 'ollama', 'openai', 'azure'
    LLM_MODEL: str = "llama3"

    # Ollama Cloud Config (primary)
    OLLAMA_CLOUD_HOST: str = "https://ollama.com"
    OLLAMA_CLOUD_API_KEY: Optional[str] = None
    OLLAMA_CLOUD_MODEL: str = "gemma4:cloud"

    # Ollama Cloud Config (secondary fallback)
    OLLAMA_CLOUD2_HOST: str = ""
    OLLAMA_CLOUD2_API_KEY: Optional[str] = None
    OLLAMA_CLOUD2_MODEL: str = "gemma4:cloud"

    # Ollama Local Config (tertiary fallback)
    OLLAMA_LOCAL_HOST: str = "http://localhost:11434"
    OLLAMA_LOCAL_MODEL: str = "llama3.2:3b"

    LLM_API_BASE: Optional[str] = None
    LLM_API_KEY: Optional[str] = None

    # --- LLM Generation Tuning ---
    LLM_TEMPERATURE: float = 0.3
    LLM_MAX_TOKENS: int = 4096
    LLM_TOP_P: float = 0.9
    LLM_TOP_K: int = 50
    LLM_RETRY_COUNT: int = 2

    # --- RAG / Retrieval Tuning ---
    # How many chunks to retrieve from DB
    TOP_K_SYSTEM: int = 5
    TOP_K_USER: int = 5
    # Minimum similarity score to consider a chunk relevant (0.0 to 1.0)
    SIMILARITY_THRESHOLD: float = 0.7
    # Embedding model dimension (must match Supabase vector size)
    EMBEDDING_DIM: int = 384
    EMBEDDING_PROVIDER: str = "huggingface"
    EMBEDDING_MODEL: str = "intfloat/multilingual-e5-small"

    # --- Resource Limits (Production tuning) ---
    # --- Supabase Auth ---
    SUPABASE_ANON_KEY: str = ""
    SUPABASE_SERVICE_KEY: str = ""
    SUPABASE_JWKS_URL: str = ""

    # --- JWT Auth ---
    JWT_SECRET: str = ""
    JWT_ALGORITHM: str = "HS256"
    JWT_EXPIRY_HOURS: int = 72

    # --- Gemini Vision ---
    GEMINI_API_KEY: str = ""

    MAX_IMAGE_SIZE_MB: int = 5
    MAX_PDF_SIZE_MB: int = 20
    MAX_AUDIO_SIZE_MB: int = 30

    # --- Pydantic Configuration ---
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding='utf-8',
        extra='ignore'
    )

    def __init__(self, **values):
        super().__init__(**values)
        self._validate_required_vars()

    def _validate_required_vars(self):
        """Validate that critical environment variables are present."""
        if not self.SUPABASE_URL:
            raise RuntimeError("Critical Error: SUPABASE_URL must be set in .env")
        if not self.SUPABASE_SERVICE_KEY and not self.SUPABASE_ANON_KEY:
            raise RuntimeError("Critical Error: SUPABASE_SERVICE_KEY or SUPABASE_ANON_KEY must be set in .env")

        if self.LLM_PROVIDER != "ollama" and not self.LLM_API_KEY:
            raise RuntimeError(f"Critical Error: LLM_API_KEY is required for provider {self.LLM_PROVIDER}")

# Singleton instance for the app
settings = Settings()
