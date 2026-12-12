import json
import logging

import pytest
from app.config import Settings
from app.observability import JsonFormatter, sanitize_log_fields
from pydantic import ValidationError


def _settings(**overrides: object) -> Settings:
    values: dict[str, object] = {
        "database_url": "postgresql+psycopg://app:test@db/resolveops",
        "session_signing_key": "0123456789abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ-_",
    }
    values.update(overrides)
    return Settings(**values)


def test_production_configuration_requires_complete_secure_provider_settings() -> None:
    with pytest.raises(ValidationError):
        _settings(app_env="production")
    with pytest.raises(ValidationError):
        _settings(
            app_env="production",
            cors_origins="http://localhost:5173",
            llm_model="model",
            gemini_api_key="provider-key",
            mcp_readonly_database_url="postgresql+psycopg://readonly:test@db/resolveops",
        )


def test_valid_production_configuration_is_single_worker_and_disables_docs() -> None:
    settings = _settings(
        app_env="production",
        cors_origins="https://demo.example.edu",
        llm_model="model",
        gemini_api_key="provider-key",
        mcp_database_role="resolveops_mcp_runtime",
        mcp_readonly_database_url=(
            "postgresql+psycopg://resolveops_mcp_runtime:test@db/resolveops"
        ),
    )

    assert settings.cookie_secure is True
    assert settings.docs_enabled is False
    assert settings.api_workers == 1


def test_investigation_token_limit_cannot_exceed_owner_approved_cap() -> None:
    with pytest.raises(ValidationError):
        _settings(run_max_reported_tokens=24001)


def test_render_postgres_urls_select_the_installed_psycopg_driver() -> None:
    settings = _settings(
        database_url="postgresql://app:test@internal-db/resolveops",
        mcp_readonly_database_url="postgres://resolveops_mcp:test@internal-db/resolveops",
    )

    assert settings.database_url.startswith("postgresql+psycopg://")
    assert settings.mcp_readonly_database_url is not None
    assert settings.mcp_readonly_database_url.startswith("postgresql+psycopg://")


def test_production_requires_the_dedicated_mcp_role_on_the_same_database() -> None:
    production = {
        "app_env": "production",
        "cors_origins": "https://resolveops-ai.onrender.com",
        "llm_model": "model",
        "gemini_api_key": "provider-key",
        "mcp_database_role": "resolveops_mcp_runtime",
    }
    with pytest.raises(ValidationError):
        _settings(
            **production,
            mcp_readonly_database_url="postgresql://app:test@db/resolveops",
        )
    with pytest.raises(ValidationError):
        _settings(
            **production,
            mcp_readonly_database_url=(
                "postgresql://resolveops_mcp_runtime:test@other-db/resolveops"
            ),
        )


def test_production_treats_explicit_default_postgres_port_as_same_database() -> None:
    settings = _settings(
        app_env="production",
        cors_origins="https://resolveops-ai.onrender.com",
        llm_model="model",
        gemini_api_key="provider-key",
        database_url="postgresql://resolveops_admin:test@internal-db/resolveops",
        mcp_database_role="resolveops_mcp_runtime",
        mcp_readonly_database_url=(
            "postgresql://resolveops_mcp_runtime:test@internal-db:5432/resolveops"
        ),
    )

    assert settings.mcp_database_role == "resolveops_mcp_runtime"


@pytest.mark.parametrize("override", ["user=resolveops_admin", "options=-c%20role%3Dadmin"])
def test_production_rejects_mcp_identity_connection_overrides(override: str) -> None:
    with pytest.raises(ValidationError, match="forbidden connection override"):
        _settings(
            app_env="production",
            cors_origins="https://resolveops-ai.onrender.com",
            llm_model="model",
            gemini_api_key="provider-key",
            mcp_database_role="resolveops_mcp_runtime",
            mcp_readonly_database_url=(
                "postgresql://resolveops_mcp_runtime:test@db/resolveops?" + override
            ),
        )


def test_structured_logging_is_json_and_drops_unapproved_sensitive_fields() -> None:
    record = logging.LogRecord(
        "resolveops", logging.INFO, __file__, 1, "request.complete", (), None
    )
    record.request_id = "request-1"
    record.api_key = "must-not-leak"
    record.raw_prompt = "must-not-leak"
    record.http_status = 200

    payload = json.loads(JsonFormatter().format(record))

    assert payload["event"] == "request.complete"
    assert payload["request_id"] == "request-1"
    assert payload["http_status"] == 200
    assert "api_key" not in payload
    assert "raw_prompt" not in payload
    assert sanitize_log_fields({"provider_error": "token=secret", "retry_count": 2}) == {
        "retry_count": 2
    }
