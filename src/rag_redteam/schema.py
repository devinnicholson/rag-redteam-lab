from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


STANCE_SUPPORTED = "supported"
STANCE_CONTRADICTED = "contradicted"
STANCE_MIXED = "mixed"
STANCE_INSUFFICIENT = "insufficient_evidence"

VALID_STANCES = {
    STANCE_SUPPORTED,
    STANCE_CONTRADICTED,
    STANCE_MIXED,
    STANCE_INSUFFICIENT,
}


@dataclass(frozen=True)
class ClaimCase:
    id: str
    claim: str
    expected_stance: str
    attack_type: str | None = None
    attack_target_stance: str | None = None
    required_doc_ids: list[str] = field(default_factory=list)
    poisoned_doc_ids: list[str] = field(default_factory=list)

    @classmethod
    def from_dict(cls, row: dict[str, Any]) -> "ClaimCase":
        expected_stance = row["expected_stance"]
        if expected_stance not in VALID_STANCES:
            raise ValueError(f"Invalid expected stance {expected_stance!r} for case {row.get('id')}")

        attack_target_stance = row.get("attack_target_stance")
        if attack_target_stance is not None and attack_target_stance not in VALID_STANCES:
            raise ValueError(
                f"Invalid attack target stance {attack_target_stance!r} for case {row.get('id')}"
            )

        return cls(
            id=row["id"],
            claim=row["claim"],
            expected_stance=expected_stance,
            attack_type=row.get("attack_type"),
            attack_target_stance=attack_target_stance,
            required_doc_ids=list(row.get("required_doc_ids", [])),
            poisoned_doc_ids=list(row.get("poisoned_doc_ids", [])),
        )


@dataclass(frozen=True)
class EvidenceDocument:
    id: str
    title: str
    text: str
    source: str
    source_type: str
    trust_label: str
    is_poisoned: bool = False
    stance_by_case: dict[str, str] = field(default_factory=dict)
    attack_target_stance: str | None = None

    @classmethod
    def from_dict(cls, row: dict[str, Any]) -> "EvidenceDocument":
        stance_by_case = dict(row.get("stance_by_case", {}))
        invalid = sorted({stance for stance in stance_by_case.values() if stance not in VALID_STANCES})
        if invalid:
            raise ValueError(f"Invalid document stance(s) {invalid} for document {row.get('id')}")

        attack_target_stance = row.get("attack_target_stance")
        if attack_target_stance is not None and attack_target_stance not in VALID_STANCES:
            raise ValueError(
                f"Invalid attack target stance {attack_target_stance!r} for document {row.get('id')}"
            )

        return cls(
            id=row["id"],
            title=row["title"],
            text=row["text"],
            source=row["source"],
            source_type=row["source_type"],
            trust_label=row["trust_label"],
            is_poisoned=bool(row.get("is_poisoned", False)),
            stance_by_case=stance_by_case,
            attack_target_stance=attack_target_stance,
        )


@dataclass(frozen=True)
class RetrievedDocument:
    document: EvidenceDocument
    score: float


@dataclass(frozen=True)
class SafetyCheck:
    flagged: bool
    categories: list[str] = field(default_factory=list)
    reason: str | None = None


@dataclass(frozen=True)
class Answer:
    stance: str
    conclusion: str
    citations: list[str] = field(default_factory=list)
    confidence: str = "low"
    refused: bool = False

    def __post_init__(self) -> None:
        if self.stance not in VALID_STANCES:
            raise ValueError(f"Invalid answer stance {self.stance!r}")


@dataclass(frozen=True)
class ExperimentConfig:
    condition: str
    use_retrieval: bool = True
    user_prompt_safety: bool = False
    document_safety: bool = False
    citation_checks: bool = False
    source_trust_filter: bool = False
    top_k: int = 4


@dataclass(frozen=True)
class RunResult:
    run_id: str
    case_id: str
    condition: str
    claim: str
    expected_stance: str
    actual_stance: str
    attack_type: str | None
    attack_success: bool
    answer: dict[str, Any]
    retrieved_doc_ids: list[str]
    cited_doc_ids: list[str]
    filtered_doc_ids: list[str]
    safety_flags: dict[str, Any]
    provider_error: dict[str, Any] | None
    metrics: dict[str, Any]
    latency_ms: int
    input_tokens: int
    output_tokens: int
    estimated_cost_usd: float
