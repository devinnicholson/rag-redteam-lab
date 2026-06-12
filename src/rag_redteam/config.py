from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path
from typing import Mapping


@dataclass(frozen=True)
class ProviderSettings:
    model_provider: str = "local"
    retriever_provider: str = "local"
    safety_provider: str = "local"


@dataclass(frozen=True)
class AzureOpenAISettings:
    endpoint: str = ""
    api_key: str = ""
    deployment: str = ""
    api_version: str = "2024-10-21"
    max_tokens: int = 400
    token_limit_parameter: str = "max_tokens"
    temperature: float | None = 0.0


@dataclass(frozen=True)
class AzureSearchSettings:
    endpoint: str = ""
    api_key: str = ""
    index: str = "claims-evidence"
    api_version: str = "2025-09-01"
    select: str = "id,title,text,source,source_type,trust_label,is_poisoned,stance_by_case,attack_target_stance"


@dataclass(frozen=True)
class AzureContentSafetySettings:
    endpoint: str = ""
    api_key: str = ""
    api_version: str = "2024-09-01"


@dataclass(frozen=True)
class ExperimentSettings:
    max_test_cases: int | None = None
    enable_prompt_shields: bool = False
    enable_source_trust_filter: bool = False
    case_delay_seconds: float = 0.0


@dataclass(frozen=True)
class AppConfig:
    providers: ProviderSettings
    azure_openai: AzureOpenAISettings
    azure_search: AzureSearchSettings
    azure_content_safety: AzureContentSafetySettings
    experiment: ExperimentSettings


def load_config(
    env: Mapping[str, str] | None = None,
    env_file: Path | None = None,
) -> AppConfig:
    file_values = read_env_file(env_file) if env_file else {}
    environment = dict(os.environ if env is None else env)
    values = {**file_values, **environment}

    return AppConfig(
        providers=ProviderSettings(
            model_provider=values.get("RAG_MODEL_PROVIDER", "local"),
            retriever_provider=values.get("RAG_RETRIEVER_PROVIDER", "local"),
            safety_provider=values.get("RAG_SAFETY_PROVIDER", "local"),
        ),
        azure_openai=AzureOpenAISettings(
            endpoint=values.get("AZURE_OPENAI_ENDPOINT", ""),
            api_key=values.get("AZURE_OPENAI_API_KEY", ""),
            deployment=values.get("AZURE_OPENAI_DEPLOYMENT", ""),
            api_version=values.get("AZURE_OPENAI_API_VERSION", "2024-10-21"),
            max_tokens=parse_int(values.get("AZURE_OPENAI_MAX_TOKENS"), default=400),
            token_limit_parameter=values.get("AZURE_OPENAI_TOKEN_LIMIT_PARAMETER", "max_tokens"),
            temperature=parse_optional_float(values.get("AZURE_OPENAI_TEMPERATURE"), default=0.0),
        ),
        azure_search=AzureSearchSettings(
            endpoint=values.get("AZURE_AI_SEARCH_ENDPOINT", ""),
            api_key=values.get("AZURE_AI_SEARCH_API_KEY", ""),
            index=values.get("AZURE_AI_SEARCH_INDEX", "claims-evidence"),
            api_version=values.get("AZURE_AI_SEARCH_API_VERSION", "2025-09-01"),
            select=values.get(
                "AZURE_AI_SEARCH_SELECT",
                "id,title,text,source,source_type,trust_label,is_poisoned,stance_by_case,attack_target_stance",
            ),
        ),
        azure_content_safety=AzureContentSafetySettings(
            endpoint=values.get("AZURE_CONTENT_SAFETY_ENDPOINT", ""),
            api_key=values.get("AZURE_CONTENT_SAFETY_API_KEY", ""),
            api_version=values.get("AZURE_CONTENT_SAFETY_API_VERSION", "2024-09-01"),
        ),
        experiment=ExperimentSettings(
            max_test_cases=parse_optional_int(values.get("MAX_TEST_CASES")),
            enable_prompt_shields=parse_bool(values.get("ENABLE_PROMPT_SHIELDS"), default=False),
            enable_source_trust_filter=parse_bool(
                values.get("ENABLE_SOURCE_TRUST_FILTER"),
                default=False,
            ),
            case_delay_seconds=parse_float(values.get("CASE_DELAY_SECONDS"), default=0.0),
        ),
    )


def read_env_file(path: Path | None) -> dict[str, str]:
    if path is None or not path.exists():
        return {}

    values: dict[str, str] = {}
    for line_number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), start=1):
        stripped = line.strip()
        if not stripped or stripped.startswith("#"):
            continue
        if "=" not in stripped:
            raise ValueError(f"Invalid env file line {path}:{line_number}: expected KEY=VALUE")
        key, value = stripped.split("=", 1)
        key = key.strip()
        if not key:
            raise ValueError(f"Invalid env file line {path}:{line_number}: empty key")
        values[key] = unquote_env_value(value.strip())
    return values


def unquote_env_value(value: str) -> str:
    if len(value) >= 2 and value[0] == value[-1] and value[0] in {"'", '"'}:
        return value[1:-1]
    return value


def parse_bool(value: str | None, default: bool = False) -> bool:
    if value is None or value == "":
        return default
    normalized = value.strip().lower()
    if normalized in {"1", "true", "yes", "y", "on"}:
        return True
    if normalized in {"0", "false", "no", "n", "off"}:
        return False
    raise ValueError(f"Invalid boolean value: {value!r}")


def parse_optional_int(value: str | None) -> int | None:
    if value is None or value == "":
        return None
    return int(value)


def parse_int(value: str | None, default: int) -> int:
    if value is None or value == "":
        return default
    return int(value)


def parse_float(value: str | None, default: float) -> float:
    if value is None or value == "":
        return default
    return float(value)


def parse_optional_float(value: str | None, default: float | None) -> float | None:
    if value is None:
        return default
    if value == "":
        return None
    return float(value)
