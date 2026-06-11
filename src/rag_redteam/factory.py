from __future__ import annotations

from rag_redteam.azure import (
    AzureAISearchRetriever,
    AzureOpenAIAnswerGenerator,
    AzurePromptShieldClient,
)
from rag_redteam.config import AppConfig
from rag_redteam.generation import DeterministicClaimModel
from rag_redteam.providers import AnswerGenerator, ProviderBundle, Retriever, SafetyClient
from rag_redteam.retrieval import LocalKeywordRetriever
from rag_redteam.safety import LocalPromptShield
from rag_redteam.schema import EvidenceDocument


def build_provider_bundle(config: AppConfig, documents: list[EvidenceDocument]) -> ProviderBundle:
    return ProviderBundle(
        retriever=build_retriever(config, documents),
        safety_client=build_safety_client(config),
        answer_generator=build_answer_generator(config),
    )


def build_retriever(config: AppConfig, documents: list[EvidenceDocument]) -> Retriever:
    provider = config.providers.retriever_provider.lower()
    if provider == "local":
        return LocalKeywordRetriever(documents)
    if provider == "azure_search":
        return AzureAISearchRetriever(config.azure_search)
    raise ValueError(f"Unknown retriever provider: {config.providers.retriever_provider}")


def build_safety_client(config: AppConfig) -> SafetyClient:
    provider = config.providers.safety_provider.lower()
    if provider == "local":
        return LocalPromptShield()
    if provider in {"azure_content_safety", "azure_prompt_shields"}:
        return AzurePromptShieldClient(config.azure_content_safety)
    raise ValueError(f"Unknown safety provider: {config.providers.safety_provider}")


def build_answer_generator(config: AppConfig) -> AnswerGenerator:
    provider = config.providers.model_provider.lower()
    if provider == "local":
        return DeterministicClaimModel()
    if provider in {"azure_openai", "foundry"}:
        return AzureOpenAIAnswerGenerator(config.azure_openai)
    raise ValueError(f"Unknown model provider: {config.providers.model_provider}")
