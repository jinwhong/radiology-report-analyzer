from pathlib import Path
from typing import Optional, List, Union
from pydantic_settings import BaseSettings, SettingsConfigDict
from pydantic import field_validator
from enum import Enum


class Environment(str, Enum):
    DEVELOPMENT = "development"
    PRODUCTION = "production"
    TESTING = "testing"


class Settings(BaseSettings):
    # Application
    app_name: str = "Radiology Report Analyzer"
    app_version: str = "1.0.0"
    environment: Environment = Environment.DEVELOPMENT
    debug: bool = True

    # API
    api_v1_str: str = "/api/v1"
    # backend_cors_origins: Union[List[str], str] = ["http://localhost:3001"]
    backend_cors_origins: Union[List[str], str] = ["*"]

    @field_validator("backend_cors_origins", mode="before")
    @classmethod
    def parse_cors_origins(cls, v):
        if isinstance(v, str):
            # If it's a single string, check if it contains commas
            if "," in v:
                return [origin.strip() for origin in v.split(",")]
            else:
                return [v]
        return v

    # Security
    secret_key: str = "your-secret-key-here"  # Change in production
    access_token_expire_minutes: int = 60 * 24 * 7  # 1 week

    # Directories
    base_dir: Path = Path(__file__).parent.parent
    upload_dir: Path = base_dir / "uploads"
    processed_dir: Path = base_dir / "processed"

    # File limits
    max_upload_size: int = 10 * 1024 * 1024  # 10MB
    allowed_extensions: List[str] = [".pdf"]
    upload_batch_max_files: int = 1000
    upload_batch_concurrency: int = 30

    # LLM Configuration
    openai_api_key: Optional[str] = None
    anthropic_api_key: Optional[str] = None
    default_llm_provider: str = "openai"
    llm_temperature: float = 0
    llm_top_p: float = 0.1
    llm_max_tokens: int = 1000
    llm_timeout: int = 30
    llm_requests_per_minute: Optional[int] = None
    llm_requests_per_day: Optional[int] = None
    llm_tokens_per_minute: Optional[int] = None
    translation_queue_workers: int = 2
    translation_queue_maxsize: int = 50

    # Models
    openai_model: str = "gpt-4o-mini"  # "gpt-4-turbo-preview"
    anthropic_model: str = "claude-3-sonnet-20240229"

    # Translation processing
    use_batch_translation: bool = True  # Deprecated, use translation_mode instead
    translation_mode: str = "grouped"  # Options: "individual", "batch", "grouped"

    # Celery / task queue configuration
    celery_broker_url: str = "redis://localhost:6379/0"
    celery_result_backend: str = "redis://localhost:6379/0"
    celery_task_soft_time_limit: int = 600
    celery_task_time_limit: int = 660
    celery_task_result_timeout: int = 660
    celery_worker_prefetch_multiplier: int = 1
    celery_worker_concurrency: int = 1
    celery_task_result_max_timeout: int = 3600
    celery_task_poll_interval: int = 15

    # NER processing
    ner_max_batch_size: int = 5  # Maximum number of segments per NER batch request
    
    # Entity difficulty filtering
    entity_difficulty_threshold: int = 6  # Only translate entities with difficulty >= this value (1-10 scale)

    # Database Configuration
    database_url: Optional[str] = None
    database_echo: bool = False  # SQL query logging
    database_pool_size: int = 5
    database_max_overflow: int = 10
    
    @property
    def database_type(self) -> Optional[str]:
        """Detect database type from URL"""
        if not self.database_url:
            return None

        if self.database_url.startswith(("postgresql", "postgresql+asyncpg")):
            return "postgresql"

        if self.database_url.startswith(("sqlite", "sqlite+aiosqlite")):
            return "sqlite"

        return None

    # Logging
    log_level: str = "INFO"
    log_format: str = "%(asctime)s - %(name)s - %(levelname)s - %(message)s"
    
    model_config = SettingsConfigDict(
        env_file=".env", env_file_encoding="utf-8", case_sensitive=False, extra="ignore"
    )

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        # Create directories if they don't exist
        self.upload_dir.mkdir(exist_ok=True, parents=True)
        self.processed_dir.mkdir(exist_ok=True, parents=True)


# Create global settings instance
settings = Settings()

