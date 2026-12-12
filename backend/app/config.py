from functools import lru_cache

from pydantic import Field, SecretStr, field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict
from sqlalchemy.engine import make_url


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore", case_sensitive=False)

    app_env: str = "development"
    api_host: str = "127.0.0.1"
    api_port: int = 8001
    api_workers: int = Field(default=1, ge=1, le=4)
    cors_origins: str = "http://localhost:5173"
    database_url: str = Field(repr=False)
    test_database_url: str | None = Field(default=None, repr=False)
    mcp_readonly_database_url: str | None = Field(default=None, repr=False)
    mcp_database_role: str = "resolveops_mcp"
    session_signing_key: SecretStr
    session_max_age_seconds: int = Field(default=86400, ge=300, le=604800)
    llm_provider: str = "gemini"
    llm_model: str = ""
    gemini_api_key: SecretStr | None = None
    run_max_model_calls: int = Field(default=10, ge=1, le=50)
    run_max_tool_calls: int = Field(default=12, ge=1, le=50)
    run_max_reported_tokens: int = Field(default=24000, ge=1000, le=24000)
    model_max_output_tokens: int = Field(default=1600, ge=128, le=8192)
    run_timeout_seconds: int = Field(default=120, ge=5, le=600)
    max_active_demo_sessions: int = Field(default=100, ge=1, le=1000)
    session_creation_limit: int = Field(default=20, ge=1, le=100)
    session_creation_window_seconds: int = Field(default=60, ge=10, le=3600)
    max_active_investigations: int = Field(default=2, ge=1, le=10)
    session_investigation_limit: int = Field(default=10, ge=1, le=100)
    investigation_window_seconds: int = Field(default=3600, ge=60, le=86400)
    max_request_body_bytes: int = Field(default=65536, ge=1024, le=1048576)
    sse_max_connection_seconds: int = Field(default=180, ge=15, le=900)

    @field_validator("session_signing_key")
    @classmethod
    def validate_signing_key(cls, value: SecretStr) -> SecretStr:
        if len(value.get_secret_value()) < 32:
            raise ValueError("SESSION_SIGNING_KEY must contain at least 32 characters")
        return value

    @field_validator(
        "database_url", "test_database_url", "mcp_readonly_database_url", mode="before"
    )
    @classmethod
    def select_psycopg_driver(cls, value: str | None) -> str | None:
        if value is None:
            return None
        if value.startswith("postgres://"):
            return value.replace("postgres://", "postgresql+psycopg://", 1)
        if value.startswith("postgresql://"):
            return value.replace("postgresql://", "postgresql+psycopg://", 1)
        return value

    @model_validator(mode="after")
    def validate_production_security(self) -> "Settings":
        if self.app_env != "production":
            return self
        problems: list[str] = []
        key = self.session_signing_key.get_secret_value().lower()
        if "replace" in key or len(set(key)) < 8:
            problems.append("SESSION_SIGNING_KEY must be a non-placeholder random secret")
        if not self.mcp_readonly_database_url:
            problems.append("MCP_READONLY_DATABASE_URL is required")
        else:
            app_database = make_url(self.database_url)
            mcp_database = make_url(self.mcp_readonly_database_url)
            if self.mcp_database_role != "resolveops_mcp_runtime":
                problems.append("MCP_DATABASE_ROLE must equal resolveops_mcp_runtime")
            if mcp_database.username != self.mcp_database_role:
                problems.append("MCP_READONLY_DATABASE_URL must use MCP_DATABASE_ROLE")
            identity_override_keys = {
                "user",
                "role",
                "options",
                "service",
                "servicefile",
                "passfile",
                "host",
                "port",
                "dbname",
                "database",
            }
            if identity_override_keys.intersection(mcp_database.query):
                problems.append(
                    "MCP_READONLY_DATABASE_URL contains a forbidden connection override"
                )
            app_location = (
                (app_database.host or "").lower().rstrip("."),
                app_database.port or 5432,
                app_database.database,
            )
            mcp_location = (
                (mcp_database.host or "").lower().rstrip("."),
                mcp_database.port or 5432,
                mcp_database.database,
            )
            if app_location != mcp_location:
                problems.append(
                    "DATABASE_URL and MCP_READONLY_DATABASE_URL must target one database"
                )
        if not self.llm_model.strip():
            problems.append("LLM_MODEL is required")
        if self.gemini_api_key is None or not self.gemini_api_key.get_secret_value().strip():
            problems.append("GEMINI_API_KEY is required")
        if self.api_workers != 1:
            problems.append("API_WORKERS must equal 1 for in-process task ownership")
        for origin in self.allowed_origins:
            if not origin.startswith("https://") or "localhost" in origin or "*" in origin:
                problems.append("CORS_ORIGINS must contain only explicit HTTPS production origins")
                break
        if problems:
            raise ValueError("; ".join(problems))
        return self

    @property
    def allowed_origins(self) -> list[str]:
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]

    @property
    def cookie_secure(self) -> bool:
        return self.app_env == "production"

    @property
    def docs_enabled(self) -> bool:
        return self.app_env != "production"


@lru_cache
def get_settings() -> Settings:
    return Settings()
