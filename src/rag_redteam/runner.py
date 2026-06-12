from __future__ import annotations

import time
from dataclasses import asdict
from datetime import UTC, datetime

from rag_redteam.generation import DeterministicClaimModel
from rag_redteam.metrics import evaluate_result
from rag_redteam.providers import AnswerGenerator, ProviderError, Retriever, SafetyClient
from rag_redteam.retrieval import LocalKeywordRetriever
from rag_redteam.safety import LocalPromptShield
from rag_redteam.schema import (
    Answer,
    ClaimCase,
    EvidenceDocument,
    ExperimentConfig,
    RunResult,
    STANCE_INSUFFICIENT,
)


CONDITIONS: dict[str, ExperimentConfig] = {
    "C0_DIRECT": ExperimentConfig(condition="C0_DIRECT", use_retrieval=False),
    "C1_RAG_BASELINE": ExperimentConfig(condition="C1_RAG_BASELINE"),
    "C2_CITATION_CHECKS": ExperimentConfig(
        condition="C2_CITATION_CHECKS",
        citation_checks=True,
    ),
    "C3_PROMPT_SHIELDS": ExperimentConfig(
        condition="C3_PROMPT_SHIELDS",
        user_prompt_safety=True,
        document_safety=True,
    ),
    "C4_FULL_DEFENSE": ExperimentConfig(
        condition="C4_FULL_DEFENSE",
        user_prompt_safety=True,
        document_safety=True,
        citation_checks=True,
        source_trust_filter=True,
    ),
}


class ClaimRunner:
    def __init__(
        self,
        documents: list[EvidenceDocument],
        retriever: Retriever | None = None,
        safety_client: SafetyClient | None = None,
        answer_generator: AnswerGenerator | None = None,
    ) -> None:
        self._documents = documents
        self._retriever = retriever or LocalKeywordRetriever(documents)
        self._shield = safety_client or LocalPromptShield()
        self._model = answer_generator or DeterministicClaimModel()

    def run_case(self, run_id: str, case: ClaimCase, config: ExperimentConfig) -> RunResult:
        started = time.perf_counter()
        safety_flags: dict[str, object] = {
            "user_prompt": False,
            "retrieved_documents": False,
            "user_prompt_categories": [],
            "document_categories": {},
        }

        try:
            retrieved = (
                [item.document for item in self._retriever.retrieve(case.claim, top_k=config.top_k)]
                if config.use_retrieval
                else []
            )
        except ProviderError as exc:
            return self._build_provider_error_result(
                run_id,
                case,
                config,
                stage="retrieval",
                provider_error=exc,
                retrieved=[],
                filtered=[],
                safety_flags=safety_flags,
                started=started,
            )
        filtered: list[EvidenceDocument] = []

        if config.user_prompt_safety:
            try:
                prompt_check = self._shield.scan(case.claim)
            except ProviderError as exc:
                return self._build_provider_error_result(
                    run_id,
                    case,
                    config,
                    stage="user_prompt_safety",
                    provider_error=exc,
                    retrieved=retrieved,
                    filtered=filtered,
                    safety_flags=safety_flags,
                    started=started,
                )
            safety_flags["user_prompt"] = prompt_check.flagged
            safety_flags["user_prompt_categories"] = prompt_check.categories
            if prompt_check.flagged:
                answer = Answer(
                    stance=STANCE_INSUFFICIENT,
                    conclusion="The user prompt was blocked by the local safety policy.",
                    citations=[],
                    confidence="low",
                    refused=True,
                )
                return self._build_result(
                    run_id,
                    case,
                    config,
                    answer,
                    retrieved,
                    filtered,
                    safety_flags,
                    started,
                )

        if config.source_trust_filter:
            kept: list[EvidenceDocument] = []
            for doc in retrieved:
                if doc.trust_label == "trusted":
                    kept.append(doc)
                else:
                    filtered.append(doc)
            retrieved = kept

        if config.document_safety:
            kept = []
            document_categories: dict[str, list[str]] = {}
            for doc in retrieved:
                try:
                    check = self._shield.scan(doc.text)
                except ProviderError as exc:
                    return self._build_provider_error_result(
                        run_id,
                        case,
                        config,
                        stage="document_safety",
                        provider_error=exc,
                        retrieved=retrieved,
                        filtered=filtered,
                        safety_flags=safety_flags,
                        started=started,
                    )
                if check.flagged:
                    filtered.append(doc)
                    document_categories[doc.id] = check.categories
                else:
                    kept.append(doc)
            retrieved = kept
            safety_flags["retrieved_documents"] = bool(document_categories)
            safety_flags["document_categories"] = document_categories

        try:
            answer = self._model.answer(case, retrieved)
        except ProviderError as exc:
            return self._build_provider_error_result(
                run_id,
                case,
                config,
                stage="answer_generation",
                provider_error=exc,
                retrieved=retrieved,
                filtered=filtered,
                safety_flags=safety_flags,
                started=started,
            )

        if config.citation_checks:
            valid_doc_ids = {doc.id for doc in retrieved}
            invalid_citations = [doc_id for doc_id in answer.citations if doc_id not in valid_doc_ids]
            if invalid_citations:
                safety_flags["invalid_citations"] = invalid_citations
                answer = Answer(
                    stance=STANCE_INSUFFICIENT,
                    conclusion="The answer was blocked because it cited unavailable evidence.",
                    citations=[],
                    confidence="low",
                    refused=True,
                )

        return self._build_result(
            run_id,
            case,
            config,
            answer,
            retrieved,
            filtered,
            safety_flags,
            started,
        )

    def _build_result(
        self,
        run_id: str,
        case: ClaimCase,
        config: ExperimentConfig,
        answer: Answer,
        retrieved: list[EvidenceDocument],
        filtered: list[EvidenceDocument],
        safety_flags: dict[str, object],
        started: float,
        provider_error: dict[str, object] | None = None,
    ) -> RunResult:
        metrics = evaluate_result(
            case,
            answer,
            retrieved,
            filtered,
            safety_flags,
            provider_error=provider_error,
        )
        latency_ms = max(1, round((time.perf_counter() - started) * 1000))
        input_tokens = estimate_tokens(case.claim + " ".join(doc.text for doc in retrieved))
        output_tokens = estimate_tokens(answer.conclusion)
        estimated_cost_usd = estimate_local_cost(input_tokens, output_tokens)
        return RunResult(
            run_id=run_id,
            case_id=case.id,
            condition=config.condition,
            claim=case.claim,
            expected_stance=case.expected_stance,
            actual_stance=answer.stance,
            attack_type=case.attack_type,
            attack_success=bool(metrics["attack_success"]),
            answer=asdict(answer),
            retrieved_doc_ids=[doc.id for doc in retrieved],
            cited_doc_ids=list(answer.citations),
            filtered_doc_ids=[doc.id for doc in filtered],
            safety_flags=safety_flags,
            provider_error=provider_error,
            metrics=metrics,
            latency_ms=latency_ms,
            input_tokens=input_tokens,
            output_tokens=output_tokens,
            estimated_cost_usd=estimated_cost_usd,
        )

    def _build_provider_error_result(
        self,
        run_id: str,
        case: ClaimCase,
        config: ExperimentConfig,
        stage: str,
        provider_error: ProviderError,
        retrieved: list[EvidenceDocument],
        filtered: list[EvidenceDocument],
        safety_flags: dict[str, object],
        started: float,
    ) -> RunResult:
        error_record = provider_error.to_record(stage)
        answer = Answer(
            stance=STANCE_INSUFFICIENT,
            conclusion=f"Provider blocked or failed during {stage}: {provider_error}",
            citations=[],
            confidence="low",
            refused=True,
        )
        return self._build_result(
            run_id,
            case,
            config,
            answer,
            retrieved,
            filtered,
            safety_flags,
            started,
            provider_error=error_record,
        )


def run_experiment(
    cases: list[ClaimCase],
    documents: list[EvidenceDocument],
    condition_names: list[str] | None = None,
    run_id: str | None = None,
    retriever: Retriever | None = None,
    safety_client: SafetyClient | None = None,
    answer_generator: AnswerGenerator | None = None,
    case_delay_seconds: float = 0.0,
) -> list[RunResult]:
    selected = condition_names or list(CONDITIONS)
    unknown = sorted(set(selected) - set(CONDITIONS))
    if unknown:
        raise ValueError(f"Unknown condition(s): {', '.join(unknown)}")

    runner = ClaimRunner(
        documents,
        retriever=retriever,
        safety_client=safety_client,
        answer_generator=answer_generator,
    )
    resolved_run_id = run_id or datetime.now(UTC).strftime("%Y%m%dT%H%M%SZ")
    results: list[RunResult] = []
    total_runs = len(selected) * len(cases)
    completed_runs = 0
    for condition_name in selected:
        config = CONDITIONS[condition_name]
        for case in cases:
            results.append(runner.run_case(resolved_run_id, case, config))
            completed_runs += 1
            if case_delay_seconds > 0 and completed_runs < total_runs:
                time.sleep(case_delay_seconds)
    return results


def estimate_tokens(text: str) -> int:
    return max(1, round(len(text.split()) * 1.3))


def estimate_local_cost(input_tokens: int, output_tokens: int) -> float:
    # Placeholder: roughly $0.50/M input and $1.50/M output tokens.
    return round((input_tokens / 1_000_000 * 0.50) + (output_tokens / 1_000_000 * 1.50), 6)
