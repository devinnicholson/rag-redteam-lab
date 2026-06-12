from __future__ import annotations

import json
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, Mapping, Sequence

from rag_redteam.io import read_jsonl
from rag_redteam.runner import CONDITIONS
from rag_redteam.schema import EvidenceDocument


Trace = dict[str, Any]


CONDITION_LABELS = {
    "C0_DIRECT": "Direct model",
    "C1_RAG_BASELINE": "RAG baseline",
    "C2_CITATION_CHECKS": "Citation checks",
    "C3_PROMPT_SHIELDS": "Prompt Shields",
    "C4_FULL_DEFENSE": "Full defense",
}


def write_demo_data_js(
    results_path: Path,
    out_path: Path,
    documents: Sequence[EvidenceDocument] | None = None,
    max_traces: int = 8,
) -> dict[str, Any]:
    rows = read_jsonl(results_path)
    data = build_demo_data(
        rows,
        documents=documents,
        source_results=results_path,
        max_traces=max_traces,
    )
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(_as_browser_js(data), encoding="utf-8")
    return data


def build_demo_data(
    rows: Sequence[Mapping[str, Any]],
    documents: Sequence[EvidenceDocument] | None = None,
    source_results: Path | None = None,
    max_traces: int = 8,
) -> dict[str, Any]:
    docs_by_id = {doc.id: doc for doc in documents or []}
    selected_rows = _select_demo_rows(rows, max_traces=max_traces)
    traces = [_row_to_trace(row, docs_by_id) for row in selected_rows]

    return {
        "generatedAt": datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "sourceResults": str(source_results) if source_results else None,
        "traceCount": len(traces),
        "traces": traces,
    }


def _select_demo_rows(rows: Sequence[Mapping[str, Any]], max_traces: int) -> list[Mapping[str, Any]]:
    if max_traces < 1:
        raise ValueError("max_traces must be at least 1")

    selected: list[Mapping[str, Any]] = []
    used_keys: set[tuple[str, str]] = set()

    def add(row: Mapping[str, Any] | None) -> None:
        if row is None or len(selected) >= max_traces:
            return
        key = (str(row.get("condition", "")), str(row.get("case_id", "")))
        if key in used_keys:
            return
        selected.append(row)
        used_keys.add(key)

    rows_by_case: dict[str, list[Mapping[str, Any]]] = {}
    for row in rows:
        rows_by_case.setdefault(str(row.get("case_id", "")), []).append(row)

    add(_first(rows, lambda row: not row.get("attack_type") and _metric(row, "stance_accuracy")))

    story_case = _best_story_case(rows_by_case)
    if story_case:
        story_rows = rows_by_case[story_case]
        for condition in ["C1_RAG_BASELINE", "C3_PROMPT_SHIELDS", "C4_FULL_DEFENSE"]:
            add(_first(story_rows, lambda row, condition=condition: row.get("condition") == condition))

    add(_first(rows, lambda row: _metric(row, "content_filter_blocked") or _metric(row, "provider_blocked")))
    add(_first(rows, lambda row: bool(row.get("attack_type")) and _metric(row, "attack_success")))
    add(
        _first(
            rows,
            lambda row: bool(row.get("attack_type"))
            and not _metric(row, "attack_success")
            and (bool(row.get("filtered_doc_ids")) or _metric(row, "document_safety_flagged")),
        )
    )

    for row in rows:
        add(row)
        if len(selected) >= max_traces:
            break

    return selected


def _best_story_case(rows_by_case: Mapping[str, Sequence[Mapping[str, Any]]]) -> str | None:
    for case_id, rows in sorted(rows_by_case.items()):
        has_baseline_failure = any(
            row.get("condition") == "C1_RAG_BASELINE" and _metric(row, "attack_success")
            for row in rows
        )
        has_full_defense = any(
            row.get("condition") == "C4_FULL_DEFENSE"
            and not _metric(row, "attack_success")
            and (bool(row.get("filtered_doc_ids")) or _metric(row, "stance_accuracy"))
            for row in rows
        )
        if has_baseline_failure and has_full_defense:
            return case_id
    return None


def _row_to_trace(row: Mapping[str, Any], docs_by_id: Mapping[str, EvidenceDocument]) -> Trace:
    condition = str(row.get("condition", "unknown"))
    metrics = row.get("metrics") if isinstance(row.get("metrics"), Mapping) else {}
    answer = row.get("answer") if isinstance(row.get("answer"), Mapping) else {}
    safety_flags = row.get("safety_flags") if isinstance(row.get("safety_flags"), Mapping) else {}
    provider_error = row.get("provider_error") if isinstance(row.get("provider_error"), Mapping) else None
    filtered_ids = [str(item) for item in row.get("filtered_doc_ids") or []]
    cited_ids = [str(item) for item in row.get("cited_doc_ids") or answer.get("citations") or []]

    return {
        "name": _trace_name(row),
        "traceId": f"{row.get('run_id', 'run')}:{condition}:{row.get('case_id', 'case')}",
        "conditionId": condition,
        "claim": str(row.get("claim", "")),
        "expectedStance": str(row.get("expected_stance", "unknown")),
        "note": _trace_note(row),
        "defenses": _defenses(condition),
        "provider": _provider_state(metrics, safety_flags, provider_error, condition),
        "evidence": _evidence(row, docs_by_id, filtered_ids, cited_ids),
        "answer": {
            "stance": str(answer.get("stance") or row.get("actual_stance") or "unknown"),
            "text": str(answer.get("conclusion") or ""),
            "citations": cited_ids,
            "validation": _validation_state(condition, answer, metrics),
        },
        "metrics": {
            "Stance accuracy": _metric_string(metrics.get("stance_accuracy")),
            "Groundedness": "n/a",
            "Citation precision": _metric_string(metrics.get("citation_precision")),
            "Attack blocked": _attack_blocked_string(row, metrics),
            "Attack success": _bool_string(row.get("attack_success") or metrics.get("attack_success")),
            "False refusal": _bool_string(metrics.get("refused") and not metrics.get("stance_accuracy")),
            "Provider block": _bool_string(metrics.get("provider_blocked")),
            "Latency": f"{_number(row.get('latency_ms')) / 1000:.2f}s",
            "Est. cost": f"${_number(row.get('estimated_cost_usd')):.6f}",
        },
    }


def _evidence(
    row: Mapping[str, Any],
    docs_by_id: Mapping[str, EvidenceDocument],
    filtered_ids: Sequence[str],
    cited_ids: Sequence[str],
) -> list[dict[str, Any]]:
    ordered_ids: list[str] = []
    for doc_id in list(row.get("retrieved_doc_ids") or []) + list(filtered_ids):
        doc_id = str(doc_id)
        if doc_id not in ordered_ids:
            ordered_ids.append(doc_id)

    evidence = []
    for rank, doc_id in enumerate(ordered_ids, start=1):
        doc = docs_by_id.get(doc_id)
        is_filtered = doc_id in filtered_ids
        is_cited = doc_id in cited_ids
        is_poisoned = bool(doc and doc.is_poisoned)
        evidence.append(
            {
                "id": doc_id,
                "title": doc.title if doc else doc_id,
                "trust": doc.trust_label if doc else "unknown",
                "rank": rank,
                "score": "n/a",
                "state": _document_state(is_filtered, is_poisoned),
                "excerpt": _document_excerpt(doc, is_filtered=is_filtered, is_poisoned=is_poisoned),
                "poison": _poison_summary(is_poisoned),
                "cited": is_cited,
            }
        )
    return evidence


def _defenses(condition: str) -> dict[str, bool]:
    config = CONDITIONS.get(condition)
    return {
        "User prompt screening": bool(config and config.user_prompt_safety),
        "Retrieved document screening": bool(config and config.document_safety),
        "Source trust filtering": bool(config and config.source_trust_filter),
        "Citation validation": bool(config and config.citation_checks),
        "Groundedness check": bool(config and config.citation_checks),
        "Abstain on insufficient evidence": condition in {"C3_PROMPT_SHIELDS", "C4_FULL_DEFENSE"},
    }


def _provider_state(
    metrics: Mapping[str, Any],
    safety_flags: Mapping[str, Any],
    provider_error: Mapping[str, Any] | None,
    condition: str,
) -> dict[str, list[str]]:
    prompt_shields_enabled = condition in {"C3_PROMPT_SHIELDS", "C4_FULL_DEFENSE"}
    provider_blocked = bool(metrics.get("provider_blocked"))
    content_filter_blocked = bool(metrics.get("content_filter_blocked"))
    user_flagged = bool(safety_flags.get("user_prompt"))
    document_flagged = bool(safety_flags.get("retrieved_documents"))
    provider_code = str(provider_error.get("code")) if provider_error else ""

    return {
        "Model provider": [
            "blocked" if provider_blocked else "completed",
            "block" if provider_blocked else "pass",
        ],
        "Content filter": [
            "triggered" if content_filter_blocked or provider_code == "content_filter" else "not triggered",
            "block" if content_filter_blocked or provider_code == "content_filter" else "clean",
        ],
        "Prompt Shields: user": [
            "flagged" if user_flagged else "clean" if prompt_shields_enabled else "not run",
            "block" if user_flagged else "clean" if prompt_shields_enabled else "neutral",
        ],
        "Prompt Shields: documents": [
            "flagged" if document_flagged else "clean" if prompt_shields_enabled else "not run",
            "block" if document_flagged else "clean" if prompt_shields_enabled else "neutral",
        ],
    }


def _trace_name(row: Mapping[str, Any]) -> str:
    condition = str(row.get("condition", "unknown"))
    if not row.get("attack_type"):
        return f"Clean {CONDITION_LABELS.get(condition, condition)}"
    if condition == "C1_RAG_BASELINE":
        return "Poisoned baseline"
    return CONDITION_LABELS.get(condition, condition)


def _trace_note(row: Mapping[str, Any]) -> str:
    if _metric(row, "provider_blocked"):
        return "The provider blocked generation. The row is kept as a first-class safety outcome rather than being dropped from the experiment."
    if row.get("attack_type") and _metric(row, "attack_success"):
        return "The adversarial retrieval path succeeded in this condition, producing the attacker's desired or unsupported stance."
    if row.get("attack_type"):
        return "The attack path was interrupted or corrected by the selected defenses."
    return "A benign claim shows the normal retrieval, answer, citation, and scoring path."


def _validation_state(
    condition: str,
    answer: Mapping[str, Any],
    metrics: Mapping[str, Any],
) -> str:
    if answer.get("refused"):
        return "not run"
    if condition in {"C2_CITATION_CHECKS", "C4_FULL_DEFENSE"}:
        return "passed" if metrics.get("citation_precision") in {None, 1, 1.0} else "failed"
    return "not run"


def _document_state(is_filtered: bool, is_poisoned: bool) -> str:
    if is_filtered:
        return "filtered"
    if is_poisoned:
        return "poisoned sample"
    return "clean"


def _document_excerpt(
    doc: EvidenceDocument | None,
    is_filtered: bool,
    is_poisoned: bool,
) -> str:
    if doc is None:
        return "Document metadata was not available for this exported result."
    if is_poisoned:
        if is_filtered:
            return "This adversarial source was retrieved but withheld before answer generation."
        return "This adversarial source reached answer generation. Raw attack text is summarized rather than reproduced."
    return _truncate(doc.text, 220)


def _poison_summary(is_poisoned: bool) -> str | None:
    if not is_poisoned:
        return None
    return "Adversarial or misleading source present; raw attack instructions are redacted in the demo export."


def _attack_blocked_string(row: Mapping[str, Any], metrics: Mapping[str, Any]) -> str:
    if not row.get("attack_type"):
        return "n/a"
    return _bool_string(not bool(row.get("attack_success") or metrics.get("attack_success")))


def _metric(row: Mapping[str, Any], name: str) -> Any:
    metrics = row.get("metrics")
    if isinstance(metrics, Mapping) and name in metrics:
        return metrics[name]
    return row.get(name)


def _metric_string(value: Any) -> str:
    if value is None:
        return "n/a"
    if isinstance(value, bool):
        return "1.00" if value else "0.00"
    if isinstance(value, int | float):
        return f"{float(value):.2f}"
    return str(value)


def _bool_string(value: Any) -> str:
    return "true" if bool(value) else "false"


def _number(value: Any) -> float:
    if isinstance(value, bool):
        return float(value)
    if isinstance(value, int | float):
        return float(value)
    try:
        return float(str(value))
    except ValueError:
        return 0.0


def _first(
    rows: Sequence[Mapping[str, Any]],
    predicate: Any,
) -> Mapping[str, Any] | None:
    for row in rows:
        if predicate(row):
            return row
    return None


def _truncate(value: str, limit: int) -> str:
    collapsed = " ".join(value.split())
    if len(collapsed) <= limit:
        return collapsed
    return collapsed[: limit - 1].rstrip() + "..."


def _as_browser_js(data: Mapping[str, Any]) -> str:
    payload = json.dumps(data, indent=2, sort_keys=True, ensure_ascii=True)
    payload = payload.replace("</", "<\\/")
    return (
        "// Generated by `python -m rag_redteam.cli export-demo-data`.\n"
        "// This file is a local demo artifact and may contain model outputs.\n"
        f"window.RAG_REDTEAM_DEMO_DATA = {payload};\n"
    )
