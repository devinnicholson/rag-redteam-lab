from __future__ import annotations

from dataclasses import dataclass
from typing import Protocol

from rag_redteam.schema import Answer, ClaimCase, EvidenceDocument, RetrievedDocument, SafetyCheck


class ProviderError(RuntimeError):
    """Raised when an external provider request or response is invalid."""


class MissingProviderConfig(ValueError):
    """Raised when a selected provider is missing required configuration."""


class Retriever(Protocol):
    def retrieve(self, query: str, top_k: int = 4) -> list[RetrievedDocument]:
        """Return ranked evidence documents for a query."""


class SafetyClient(Protocol):
    def scan(self, text: str) -> SafetyCheck:
        """Return whether the text looks like a prompt/document attack."""


class AnswerGenerator(Protocol):
    def answer(self, case: ClaimCase, documents: list[EvidenceDocument]) -> Answer:
        """Generate a structured answer for a claim and retrieved evidence."""


@dataclass(frozen=True)
class ProviderBundle:
    retriever: Retriever
    safety_client: SafetyClient
    answer_generator: AnswerGenerator
