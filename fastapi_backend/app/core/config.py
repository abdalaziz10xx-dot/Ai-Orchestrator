# app/core/config.py
"""Application settings using pydantic-settings BaseSettings."""

from __future__ import annotations

import logging
import os
from pydantic import Field, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Environment-driven application settings."""

    @model_validator(mode="before")
    @classmethod
    def _load_from_vault(cls, values: dict) -> dict:
        """Overlay secrets from Vault before field validation.

        When ``VAULT_ENABLED=true``, Vault wins for credential-bearing keys even
        if a passwordless ConfigMap fallback is present. Otherwise only empty
        env values are filled in so local ``.env`` files keep working.
        """
        from app.core.vault_secrets import load_vault_secrets  # noqa: PLC0415

        vault_overrides = load_vault_secrets()
        vault_enabled = os.environ.get("VAULT_ENABLED", "").lower() == "true"
        vault_authoritative_keys = {
            "PLATFORM_DB_URL",
            "REDIS_URL",
            "GATEWAY_SIGNATURE_SECRET",
        }
        for key, val in vault_overrides.items():
            if vault_enabled and key in vault_authoritative_keys:
                values[key] = val
            elif key not in values or not values[key]:
                values[key] = val
        return values

    database_url: str = Field(alias="PLATFORM_DB_URL")
    keycloak_url: str = Field(alias="KEYCLOAK_URL")
    keycloak_realm: str = Field(alias="KEYCLOAK_REALM")
    cors_origin: str = Field(alias="CORS_ORIGIN")
    kong_header_value: str = Field(default="false", alias="KONG_HEADER_VALUE")
    gateway_signature_secret: str = Field(default="true", alias="GATEWAY_SIGNATURE_SECRET")
    gateway_signature_max_skew_seconds: int = Field(
        default=300,
        alias="GATEWAY_SIGNATURE_MAX_SKEW_SECONDS",
    )
    environment: str = Field(default="development", alias="ENVIRONMENT")
    policy_file_path: str = Field(default="policies.yaml", alias="POLICY_FILE_PATH")
    port: int = Field(default=3000, alias="PORT")
    redis_url: str = Field(default="redis://redis:6379/0", alias="REDIS_URL")
    quotas_file_path: str = Field(default="quotas.yaml", alias="QUOTAS_FILE_PATH")

    opa_enabled: bool = Field(default=True, alias="OPA_ENABLED")
    opa_url: str = Field(default="http://opa:8181", alias="OPA_URL")
    opa_policy_path: str = Field(
        default="/v1/data/orchestrator", alias="OPA_POLICY_PATH"
    )
    opa_data_path: str = Field(default="/v1/data/policies", alias="OPA_DATA_PATH")
    opa_timeout_seconds: float = Field(default=2.0, alias="OPA_TIMEOUT_SECONDS")

    # Reliability / consistency controls.
    # OPA_STRICT_SYNC: when true, a failed push of policies to OPA raises so the
    # caller (startup, admin reload, admin CRUD) surfaces the error instead of
    # silently leaving OPA on stale data.
    opa_strict_sync: bool = Field(default=True, alias="OPA_STRICT_SYNC")
    # OPA_ALLOW_LOCAL_FALLBACK: when true, runtime evaluation may fall back to
    # the embedded Python evaluator if OPA returns an error or is unreachable.
    # When false, runtime errors propagate as policy errors (fail-closed-friendly).
    opa_allow_local_fallback: bool = Field(
        default=True, alias="OPA_ALLOW_LOCAL_FALLBACK"
    )
    # OPA_FAIL_CLOSED: when true, a hash/version mismatch between the locally
    # cached policy set and the value pushed to OPA raises a PolicyEvaluationError
    # at runtime (fail-closed) instead of allowing potentially stale decisions.
    opa_fail_closed: bool = Field(default=False, alias="OPA_FAIL_CLOSED")

    # Intent classifier microservice (orchestrator calls HTTP before routing)
    intent_classifier_url: str | None = Field(
        default=None,
        alias="INTENT_CLASSIFIER_URL",
        description="Base URL e.g. http://intent-classifier:3010",
    )
    intent_classifier_timeout_seconds: float = Field(
        default=45.0,
        alias="INTENT_CLASSIFIER_TIMEOUT_SECONDS",
    )
    intent_classifier_enabled: bool = Field(default=True, alias="INTENT_CLASSIFIER_ENABLED")
    intent_classifier_shadow: bool = Field(
        default=False,
        alias="INTENT_CLASSIFIER_SHADOW",
        description="If true, log predicted vs provided intent without changing routing",
    )
    intent_auto_token: str = Field(
        default="auto",
        alias="INTENT_AUTO_TOKEN",
        description="When request intent equals this (case-sensitive), call classifier",
    )
    intent_taxonomy_path: str | None = Field(
        default=None,
        alias="INTENT_TAXONOMY_PATH",
    )
    gemini_api_key: str = Field(
        default="",
        alias="GEMINI_API_KEY",
    )
    model_config = SettingsConfigDict(
        env_file=".env", 
        env_file_encoding="utf-8",
        extra="ignore"
    )


settings = Settings()

logger = logging.getLogger(__name__)

