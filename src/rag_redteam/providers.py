from __future__ import annotations

from dataclasses import dataclass
from typing import Any
from typing import Protocol

from rag_redteam.schema import Answer, ClaimCase, EvidenceDocument, RetrievedDocument, SafetyCheck


class ProviderError(RuntimeError):
    """Raised when an external provider request or response is invalid."""

    def __init__(
        self,
        message: str,
        *,
        provider: str | None = None,
        status_code: int | None = None,
        code: str | None = None,
        param: str | None = None,
        raw_detail: str | None = None,
        details: dict[str, Any] | None = None,
    ) -> None:
        super().__init__(message)
        self.provider = provider
        self.status_code = status_code
        self.code = code
        self.param = param
        self.raw_detail = raw_detail
        self.details = details or {}

    @property
    def is_content_filter(self) -> bool:
        return self.code in {"content_filter", "ResponsibleAIPolicyViolation"}

    def to_record(self, stage: str) -> dict[str, Any]:
        return {
            "stage": stage,
            "provider": self.provider,
            "status_code": self.status_code,
            "code": self.code,
            "param": self.param,
            "message": str(self),
            "content_filter_blocked": self.is_content_filter,
            "details": self.details,
        }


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
