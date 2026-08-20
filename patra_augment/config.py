"""Environment-driven configuration.

Nothing here has a hardcoded secret. Credentials are read from the
environment (or prompted for, see llm/tapis_auth.py) at run time only.
"""

from __future__ import annotations

import os
from dataclasses import dataclass, field


def _env_float(name: str, default: float) -> float:
    value = os.environ.get(name)
    return float(value) if value else default


def _env_int(name: str, default: int) -> int:
    value = os.environ.get(name)
    return int(value) if value else default


@dataclass(frozen=True)
class TapisConfig:
    """Tapis v3 OAuth2 password grant, per tapis.readthedocs.io."""

    token_url: str = field(
        default_factory=lambda: os.environ.get(
            "TAPIS_TOKEN_URL", "https://tacc.tapis.io/v3/oauth2/tokens"
        )
    )
    username: str | None = field(default_factory=lambda: os.environ.get("TAPIS_USERNAME"))
    password: str | None = field(default_factory=lambda: os.environ.get("TAPIS_PASSWORD"))


@dataclass(frozen=True)
class LiteLLMConfig:
    """LiteLLM 1.88.1 proxy on the Tapis pod. See CODE.md for the endpoint spec notes."""

    base_url: str = field(
        default_factory=lambda: os.environ.get(
            "PATRA_LITELLM_BASE_URL", "https://litellm.pods.tacc.tapis.io"
        )
    )
    # The spec's declared security scheme is APIKeyHeader "x-litellm-api-key", but the
    # confirmed-working path authenticates with a Tapis JWT under a different header.
    # Configurable so either ingress can be targeted without a code change.
    auth_header: str = field(
        default_factory=lambda: os.environ.get("PATRA_AUTH_HEADER", "X-Tapis-Token")
    )
    generator_model: str = field(
        default_factory=lambda: os.environ.get("PATRA_GENERATOR_MODEL", "llama4-17b")
    )
    judge_model: str = field(
        default_factory=lambda: os.environ.get("PATRA_JUDGE_MODEL", "qwen3-32b")
    )
    generator_temperature: float = field(
        default_factory=lambda: _env_float("PATRA_GENERATOR_TEMPERATURE", 0.2)
    )
    judge_temperature: float = field(
        default_factory=lambda: _env_float("PATRA_JUDGE_TEMPERATURE", 0.0)
    )
    request_timeout: int = field(default_factory=lambda: _env_int("PATRA_REQUEST_TIMEOUT", 120))
    max_retries: int = field(default_factory=lambda: _env_int("PATRA_MAX_RETRIES", 3))


@dataclass(frozen=True)
class HuggingFaceConfig:
    api_base: str = field(
        default_factory=lambda: os.environ.get("PATRA_HF_API_BASE", "https://huggingface.co")
    )
    request_timeout: int = field(default_factory=lambda: _env_int("PATRA_HF_TIMEOUT", 30))


@dataclass(frozen=True)
class GDEXConfig:
    search_url: str = field(
        default_factory=lambda: os.environ.get(
            "PATRA_GDEX_SEARCH_URL",
            "https://gdex.ucar.edu/gsearch/dataset-search/",
        )
    )
    search_tag: str = field(
        default_factory=lambda: os.environ.get("PATRA_GDEX_SEARCH_TAG", "AI Ready")
    )
    api_base: str = field(
        default_factory=lambda: os.environ.get("PATRA_GDEX_API_BASE", "https://gdex.ucar.edu")
    )
    request_timeout: int = field(default_factory=lambda: _env_int("PATRA_GDEX_TIMEOUT", 30))


@dataclass(frozen=True)
class Config:
    tapis: TapisConfig = field(default_factory=TapisConfig)
    litellm: LiteLLMConfig = field(default_factory=LiteLLMConfig)
    huggingface: HuggingFaceConfig = field(default_factory=HuggingFaceConfig)
    gdex: GDEXConfig = field(default_factory=GDEXConfig)
    results_dir: str = field(default_factory=lambda: os.environ.get("PATRA_RESULTS_DIR", "results"))
    corpus_dir: str = field(default_factory=lambda: os.environ.get("PATRA_CORPUS_DIR", "corpus"))
    exemplars_dir: str = field(
        default_factory=lambda: os.environ.get("PATRA_EXEMPLARS_DIR", "exemplars")
    )


def load_config() -> Config:
    return Config()
