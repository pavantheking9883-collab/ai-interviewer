"""
Application Configuration
==========================
Centralised settings via Pydantic BaseSettings.

All configuration is loaded from environment variables (or .env file in dev).
In production, secrets are injected from AWS Secrets Manager via environment.

Never access os.environ directly — always use get_settings().
"""

from __future__ import annotations

from functools import lru_cache
from typing import Literal

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    """
    Application settings — loaded from environment variables.

    Required in production (no defaults):
        DATABASE_URL, REDIS_URL, JWT_PRIVATE_KEY_PATH, JWT_PUBLIC_KEY_PATH,
        GEMINI_API_KEY, SECRET_KEY

    All others have safe defaults.
    """

    # ── App ───────────────────────────────────────────────────────────────
    APP_NAME: str = Field(default="AI Interview Platform", description="Application name")
    APP_VERSION: str = Field(default="1.0.0", description="Application version (semver)")
    ENVIRONMENT: Literal["dev", "development", "staging", "production", "test"] = Field(
        default="dev", description="Deployment environment"
    )
    DEBUG: bool = Field(default=False, description="Enable debug mode (never True in production)")
    SECRET_KEY: str = Field(default="dev-secret-key-change-in-production", description="App secret key")

    # ── API ───────────────────────────────────────────────────────────────
    API_V1_PREFIX: str = Field(default="/v1", description="API version prefix")
    ALLOWED_ORIGINS: list[str] = Field(
        default=["http://localhost:3000", "http://localhost:8080"],
        description="CORS allowed origins",
    )

    # ── Database ──────────────────────────────────────────────────────────
    DATABASE_URL: str = Field(
        default="postgresql+asyncpg://interview_user:interview_pass@localhost:5432/interview_db",
        description="Primary database URL (write)",
    )
    DATABASE_URL_REPLICA: str | None = Field(
        default=None,
        description="Read replica URL (optional — falls back to primary if not set)",
    )
    DB_POOL_SIZE: int = Field(default=25, ge=1, le=100, description="SQLAlchemy connection pool size")
    DB_MAX_OVERFLOW: int = Field(default=10, ge=0, le=50, description="SQLAlchemy max overflow connections")
    DB_POOL_TIMEOUT: int = Field(default=30, ge=1, description="Connection pool timeout (seconds)")
    DB_ECHO: bool = Field(default=False, description="Echo SQL queries (debug only)")

    # ── Redis ─────────────────────────────────────────────────────────────
    REDIS_URL: str = Field(
        default="redis://localhost:6379/0",
        description="Redis connection URL",
    )
    REDIS_SESSION_TTL: int = Field(default=900, ge=60, description="Session state TTL in Redis (seconds)")
    REDIS_MAX_CONNECTIONS: int = Field(default=100, ge=1, description="Redis connection pool size")

    # ── Authentication ────────────────────────────────────────────────────
    JWT_PRIVATE_KEY_PATH: str = Field(
        default="./secrets/jwt_private.pem",
        description="Path to RS256 private key (PEM format)",
    )
    JWT_PUBLIC_KEY_PATH: str = Field(
        default="./secrets/jwt_public.pem",
        description="Path to RS256 public key (PEM format)",
    )
    JWT_ACCESS_TOKEN_TTL_MINUTES: int = Field(default=15, ge=1, description="Access token TTL in minutes")
    JWT_REFRESH_TOKEN_TTL_DAYS: int = Field(default=7, ge=1, description="Refresh token TTL in days")
    JWT_ALGORITHM: str = Field(default="RS256", description="JWT signing algorithm (do not change)")

    # ── LLM Provider ──────────────────────────────────────────────────────
    GEMINI_API_KEY: str = Field(default="", description="Google Gemini API key")
    GEMINI_MODEL: str = Field(default="gemini-1.5-pro", description="Gemini model name")
    GEMINI_MAX_TOKENS: int = Field(default=1024, ge=1, le=8192, description="Gemini max output tokens")
    GEMINI_TEMPERATURE: float = Field(default=0.7, ge=0.0, le=2.0, description="Gemini temperature")
    GEMINI_TIMEOUT_SECONDS: int = Field(default=15, ge=1, description="Gemini API timeout")

    # ── STT (Faster-Whisper) ──────────────────────────────────────────────
    WHISPER_MODEL_SIZE: Literal["tiny", "base", "small", "medium", "large-v3"] = Field(
        default="base", description="Faster-Whisper model size"
    )
    WHISPER_DEVICE: Literal["cpu", "cuda", "auto"] = Field(
        default="auto", description="Inference device (auto detects GPU)"
    )
    WHISPER_COMPUTE_TYPE: Literal["int8", "float16", "float32"] = Field(
        default="int8", description="Compute type (int8 fastest, float32 most accurate)"
    )
    WHISPER_LANGUAGE: str = Field(default="en", description="Default transcription language")

    # ── TTS (Edge-TTS) ────────────────────────────────────────────────────
    TTS_DEFAULT_VOICE: str = Field(default="en-US-AriaNeural", description="Default TTS voice")
    TTS_DEFAULT_RATE: str = Field(default="+0%", description="TTS speaking rate adjustment")
    TTS_OUTPUT_FORMAT: Literal["pcm", "mp3", "wav"] = Field(
        default="pcm", description="TTS audio output format"
    )

    # ── Rate Limiting ─────────────────────────────────────────────────────
    RATE_LIMIT_ANONYMOUS_REQUESTS_PER_MINUTE: int = Field(default=20, ge=1)
    RATE_LIMIT_AUTHENTICATED_REQUESTS_PER_MINUTE: int = Field(default=100, ge=1)
    RATE_LIMIT_PREMIUM_REQUESTS_PER_MINUTE: int = Field(default=500, ge=1)
    RATE_LIMIT_LOGIN_ATTEMPTS_PER_MINUTE: int = Field(default=5, ge=1, description="Login attempts per IP per minute")

    # ── File Uploads ──────────────────────────────────────────────────────
    MAX_RESUME_SIZE_MB: int = Field(default=50, ge=1, le=100, description="Max resume upload size (MB)")
    ALLOWED_RESUME_EXTENSIONS: list[str] = Field(
        default=[".pdf", ".docx", ".txt"],
        description="Allowed resume file extensions",
    )
    MAX_AUDIO_DURATION_SECONDS: int = Field(
        default=120, ge=1, description="Max user audio duration per turn (seconds)"
    )

    # ── Performance Budgets ───────────────────────────────────────────────
    # These mirror docs/performance/PERFORMANCE_BUDGET.md
    PERFORMANCE_BUDGET_VAD_P95_MS: int = Field(default=50)
    PERFORMANCE_BUDGET_STT_P95_MS: int = Field(default=500)
    PERFORMANCE_BUDGET_LLM_P95_MS: int = Field(default=1500)
    PERFORMANCE_BUDGET_TTS_P95_MS: int = Field(default=800)
    PERFORMANCE_BUDGET_E2E_TURN_P95_MS: int = Field(default=4000)
    PERFORMANCE_BUDGET_API_RESPONSE_P95_MS: int = Field(default=200)
    PERFORMANCE_BUDGET_DB_QUERY_P95_MS: int = Field(default=50)
    PERFORMANCE_BUDGET_REDIS_OP_P95_MS: int = Field(default=10)

    # ── Feature Flags ─────────────────────────────────────────────────────
    # Auth
    FEATURE_AUTH_JWT: bool = Field(default=True)
    FEATURE_AUTH_OAUTH_GOOGLE: bool = Field(default=False)
    FEATURE_AUTH_OAUTH_GITHUB: bool = Field(default=False)
    FEATURE_AUTH_MFA: bool = Field(default=False)

    # Voice pipeline
    FEATURE_VOICE_VAD_WEBRTC: bool = Field(default=True)
    FEATURE_VOICE_STT_WHISPER: bool = Field(default=True)

    # LLM
    FEATURE_LLM_GEMINI: bool = Field(default=True)
    FEATURE_LLM_OPENAI: bool = Field(default=False)
    FEATURE_LLM_OLLAMA: bool = Field(default=False)
    FEATURE_LLM_FALLBACK_LIBRARY: bool = Field(default=True)
    FEATURE_LLM_STREAMING: bool = Field(default=True)

    # Interview types
    FEATURE_INTERVIEW_TECHNICAL: bool = Field(default=True)
    FEATURE_INTERVIEW_BEHAVIORAL: bool = Field(default=True)
    FEATURE_INTERVIEW_PANEL: bool = Field(default=False)
    FEATURE_INTERVIEW_GROUP_DISCUSSION: bool = Field(default=False)

    # Engines
    FEATURE_ENGINE_DECISION: bool = Field(default=True)
    FEATURE_ENGINE_EVALUATION: bool = Field(default=True)
    FEATURE_ENGINE_EMOTION: bool = Field(default=False)
    FEATURE_ENGINE_SCORING: bool = Field(default=True)
    FEATURE_ENGINE_CONTEXT_ENRICHER: bool = Field(default=True)

    # TTS
    FEATURE_TTS_EDGE: bool = Field(default=True)
    FEATURE_TTS_ELEVENLABS: bool = Field(default=False)
    FEATURE_TTS_SENTENCE_BUFFERING: bool = Field(default=True)

    # Analytics
    FEATURE_ANALYTICS_SESSION_INSIGHTS: bool = Field(default=True)
    FEATURE_ANALYTICS_EXPORT_PDF: bool = Field(default=True)
    FEATURE_ANALYTICS_EXPORT_CSV: bool = Field(default=False)

    # ── Observability ─────────────────────────────────────────────────────
    OTEL_EXPORTER_ENDPOINT: str | None = Field(
        default=None,
        description="OpenTelemetry exporter endpoint (e.g. http://jaeger:4317). None = no-op.",
    )
    PROMETHEUS_METRICS_ENABLED: bool = Field(default=True, description="Enable Prometheus /metrics endpoint")
    LOG_LEVEL: Literal["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"] = Field(
        default="INFO", description="Root log level"
    )

    # ── AWS (production) ──────────────────────────────────────────────────
    AWS_REGION: str = Field(default="us-east-1", description="AWS region")
    S3_BUCKET_NAME: str = Field(default="interview-platform-dev", description="S3 bucket for uploads")
    AWS_ACCESS_KEY_ID: str | None = Field(default=None, description="AWS access key (use IAM roles in production)")
    AWS_SECRET_ACCESS_KEY: str | None = Field(default=None, description="AWS secret key (use IAM roles in production)")

    # ── Validators ────────────────────────────────────────────────────────

    @field_validator("ENVIRONMENT")
    @classmethod
    def validate_environment(cls, v: str) -> str:
        allowed = {"dev", "development", "staging", "production", "test"}
        if v not in allowed:
            raise ValueError(f"ENVIRONMENT must be one of {allowed}, got '{v}'")
        return v

    @field_validator("DEBUG")
    @classmethod
    def validate_debug_not_in_production(cls, v: bool, info) -> bool:
        env = info.data.get("ENVIRONMENT", "dev")
        if v and env == "production":
            raise ValueError("DEBUG must be False in production")
        return v

    @field_validator("JWT_ALGORITHM")
    @classmethod
    def validate_jwt_algorithm(cls, v: str) -> str:
        if v != "RS256":
            raise ValueError("JWT_ALGORITHM must be RS256 (see ADR-0012)")
        return v

    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"
        case_sensitive = True
        extra = "ignore"  # Ignore unknown env vars (useful for cloud environments)


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """
    Return the singleton Settings instance.

    Uses LRU cache so the .env file is read only once.
    In tests, call get_settings.cache_clear() to reload settings.

    Usage:
        from app.config import get_settings
        settings = get_settings()
    """
    return Settings()
