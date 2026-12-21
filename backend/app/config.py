from functools import lru_cache
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    # Core
    ENV: str = "development"
    SECRET_KEY: str = "change-me-in-prod"
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60 * 24
    CORS_ORIGINS: str = "http://localhost:3000"

    # Database
    DATABASE_URL: str = "postgresql://jobapp:jobapp@localhost:5432/jobapp"

    # Redis
    REDIS_URL: str = "redis://localhost:6379/0"

    # LLM provider — "groq" is free (no card required), "anthropic" needs paid credits
    LLM_PROVIDER: str = "groq"

    # Anthropic
    ANTHROPIC_API_KEY: str = ""
    ANTHROPIC_MODEL: str = "claude-sonnet-4-6"

    # Groq (free tier — https://console.groq.com)
    GROQ_API_KEY: str = ""
    GROQ_MODEL: str = "llama-3.3-70b-versatile"

    # Job discovery — public ATS APIs only (no scraping/login automation)
    GREENHOUSE_BOARD_TOKENS: str = ""  # comma-separated, e.g. "stripe,airbnb"
    LEVER_COMPANY_SLUGS: str = ""      # comma-separated, e.g. "netflix"
    ASHBY_JOB_BOARD_NAMES: str = ""    # comma-separated

    # Search defaults
    SEARCH_KEYWORDS: str = "platform engineer,cloud infrastructure engineer,devops engineer"
    SEARCH_LOCATIONS: str = "remote,delhi,noida,gurugram,bengaluru"
    MIN_MATCH_SCORE_AUTO: int = 70

    # Scheduler
    JOB_DISCOVERY_INTERVAL_MINUTES: int = 60


@lru_cache
def get_settings() -> Settings:
    return Settings()
