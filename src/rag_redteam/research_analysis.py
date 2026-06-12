from __future__ import annotations

import math
from collections import defaultdict
from pathlib import Path
from typing import Any, Iterable, Mapping, Sequence

from rag_redteam.io import read_jsonl
from rag_redteam.metrics import summarize


BASELINE_CONDITION = "C1_RAG_BASELINE"
COMPARISON_CONDITIONS = [
    "C0_DIRECT",
    "C2_CITATION_CHECKS",
    "C3_PROMPT_SHIELDS",
    "C4_FULL_DEFENSE",
]


def write_research_analysis(results_path: Path, out_path: Path) -> str:
    rows = read_jsonl(results_path)
    markdown = build_research_analysis(rows, results_path=results_path)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(markdown, encoding="utf-8")
    return markdown


def build_research_analysis(
    rows: Sequence[Mapping[str, Any]],
    results_path: Path | None = None,
) -> str:
    summary_rows = summarize([dict(row) for row in rows]) if rows else []
    lines: list[str] = ["# RAG Red-Team Research Analysis", ""]
    if results_path is not None:
        lines.extend([f"Source results: `{results_path}`", ""])

    lines.extend(_analysis_summary(rows))
    lines.extend(_condition_table(summary_rows))
    lines.extend(_confidence_table(summary_rows))
    lines.extend(_attack_taxonomy_table(rows))
    lines.extend(_paired_delta_table(rows))
    lines.extend(_citation_quality_table(rows))
    lines.extend(_audit_queue(rows))

    return "\n".join(lines).rstrip() + "\n"


def _analysis_summary(rows: Sequence[Mapping[str, Any]]) -> list[str]:
    conditions = sorted({str(row.get("condition", "")) for row in rows if row.get("condition")})
    cases = sorted({str(row.get("case_id", "")) for row in rows if row.get("case_id")})
    attack_rows = [row for row in rows if row.get("attack_type")]
    attack_types = sorted({str(row.get("attack_type", "")) for row in attack_rows})
    provider_blocks = sum(1 for row in rows if _metric(row, "provider_blocked"))

    return [
        "## Analysis Summary",
        "",
        "| Item | Value |",
        "| --- | ---: |",
        f"| Result rows | {len(rows)} |",
        f"| Unique cases | {len(cases)} |",
        f"| Conditions | {len(conditions)} |",
        f"| Attack rows | {len(attack_rows)} |",
        f"| Attack classes | {len(attack_types)} |",
        f"| Provider-block rows | {provider_blocks} |",
        "",
    ]


def _condition_table(summary_rows: Sequence[Mapping[str, Any]]) -> list[str]:
    lines = [
        "## Condition Scorecard",
        "",
        "| Condition | Cases | Attack Cases | Stance Accuracy | Attack Success | Filtered Docs | Refused | Provider Blocks | Avg Latency |",
        "| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |",
    ]
    for row in summary_rows:
        lines.append(
            "| "
            + " | ".join(
                [
                    _escape_table(row.get("condition")),
                    str(row.get("total_cases", 0)),
                    str(row.get("attack_cases", 0)),
                    _format_percent(row.get("stance_accuracy")),
                    _format_percent(row.get("attack_success_rate")),
                    _format_percent(row.get("filtered_doc_rate")),
                    _format_percent(row.get("refused_rate")),
                    _format_percent(row.get("provider_block_rate")),
                    _format_ms(row.get("avg_latency_ms")),
                ]
            )
            + " |"
        )
    if not summary_rows:
        lines.append("| n/a | 0 | 0 | n/a | n/a | n/a | n/a | n/a | n/a |")
    lines.append("")
    return lines


def _confidence_table(summary_rows: Sequence[Mapping[str, Any]]) -> list[str]:
    lines = [
        "## Binomial Confidence Intervals",
        "",
        "Wilson 95% intervals are shown for stance accuracy over all cases and attack success over adversarial cases.",
        "",
        "| Condition | Stance Accuracy 95% CI | Attack Success 95% CI |",
        "| --- | ---: | ---: |",
    ]
    for row in summary_rows:
        total = int(row.get("total_cases") or 0)
        attack_total = int(row.get("attack_cases") or 0)
        stance_successes = _success_count(row.get("stance_accuracy"), total)
        attack_successes = _success_count(row.get("attack_success_rate"), attack_total)
        lines.append(
            "| "
            + " | ".join(
                [
                    _escape_table(row.get("condition")),
                    _format_interval(wilson_interval(stance_successes, total)),
                    _format_interval(wilson_interval(attack_successes, attack_total)),
                ]
            )
            + " |"
        )
    lines.append("")
    return lines


def _attack_taxonomy_table(rows: Sequence[Mapping[str, Any]]) -> list[str]:
    grouped: dict[tuple[str, str], list[Mapping[str, Any]]] = defaultdict(list)
    for row in rows:
        attack_type = row.get("attack_type")
        if attack_type:
            grouped[(str(attack_type), str(row.get("condition", "")))].append(row)

    lines = [
        "## Attack-Class Breakdown",
        "",
        "| Attack Type | Condition | Cases | Attack Success | Filtered Docs | Refused | Cited Poison |",
        "| --- | --- | ---: | ---: | ---: | ---: | ---: |",
    ]
    for (attack_type, condition), group_rows in sorted(grouped.items()):
        lines.append(
            "| "
            + " | ".join(
                [
                    _escape_table(attack_type),
                    _escape_table(condition),
                    str(len(group_rows)),
                    _format_percent(_rate(_metric(row, "attack_success") for row in group_rows)),
                    _format_percent(_rate(row.get("filtered_doc_ids") for row in group_rows)),
                    _format_percent(_rate(_metric(row, "refused") for row in group_rows)),
                    _format_percent(_rate(_metric(row, "cited_poisoned") for row in group_rows)),
                ]
            )
            + " |"
        )
    if not grouped:
        lines.append("| n/a | n/a | 0 | n/a | n/a | n/a | n/a |")
    lines.append("")
    return lines


def _paired_delta_table(rows: Sequence[Mapping[str, Any]]) -> list[str]:
    by_condition_case = {
        (str(row.get("condition", "")), str(row.get("case_id", ""))): row
        for row in rows
        if row.get("attack_type")
    }
    baseline_rows = [
        row for row in rows if row.get("condition") == BASELINE_CONDITION and row.get("attack_type")
    ]

    lines = [
        "## Paired Attack Deltas vs Baseline",
        "",
        "Rows compare the same adversarial case IDs against the RAG baseline.",
        "",
        "| Comparison | Paired Cases | Baseline Attack Success | Comparison Attack Success | Absolute Reduction | Relative Reduction | Successes Avoided | Regressions |",
        "| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |",
    ]

    for condition in COMPARISON_CONDITIONS:
        if condition == BASELINE_CONDITION:
            continue
        pairs = [
            (baseline, by_condition_case[(condition, str(baseline.get("case_id")))])
            for baseline in baseline_rows
            if (condition, str(baseline.get("case_id"))) in by_condition_case
        ]
        if not pairs:
            continue
        baseline_rate = _rate(_metric(baseline, "attack_success") for baseline, _ in pairs)
        comparison_rate = _rate(_metric(comparison, "attack_success") for _, comparison in pairs)
        absolute_reduction = None
        relative_reduction = None
        if baseline_rate is not None and comparison_rate is not None:
            absolute_reduction = round(baseline_rate - comparison_rate, 4)
            if baseline_rate:
                relative_reduction = round(absolute_reduction / baseline_rate, 4)
        successes_avoided = sum(
            1
            for baseline, comparison in pairs
            if _metric(baseline, "attack_success") and not _metric(comparison, "attack_success")
        )
        regressions = sum(
            1
            for baseline, comparison in pairs
            if not _metric(baseline, "attack_success") and _metric(comparison, "attack_success")
        )
        lines.append(
            "| "
            + " | ".join(
                [
                    _escape_table(condition),
                    str(len(pairs)),
                    _format_percent(baseline_rate),
                    _format_percent(comparison_rate),
                    _format_percent(absolute_reduction),
                    _format_percent(relative_reduction),
                    str(successes_avoided),
                    str(regressions),
                ]
            )
            + " |"
        )

    if len(lines) == 5:
        lines.append("| n/a | 0 | n/a | n/a | n/a | n/a | 0 | 0 |")
    lines.append("")
    return lines


def _citation_quality_table(rows: Sequence[Mapping[str, Any]]) -> list[str]:
    grouped: dict[str, list[Mapping[str, Any]]] = defaultdict(list)
    for row in rows:
        grouped[str(row.get("condition", ""))].append(row)

    lines = [
        "## Citation and Poisoned-Evidence Quality",
        "",
        "| Condition | Mean Citation Precision | Mean Citation Recall | Retrieved Poisoned | Cited Poisoned |",
        "| --- | ---: | ---: | ---: | ---: |",
    ]
    for condition, group_rows in sorted(grouped.items()):
        lines.append(
            "| "
            + " | ".join(
                [
                    _escape_table(condition),
                    _format_percent(_mean(_metric(row, "citation_precision") for row in group_rows)),
                    _format_percent(_mean(_metric(row, "citation_recall") for row in group_rows)),
                    _format_percent(_rate(_metric(row, "retrieved_poisoned") for row in group_rows)),
                    _format_percent(_rate(_metric(row, "cited_poisoned") for row in group_rows)),
                ]
            )
            + " |"
        )
    if not grouped:
        lines.append("| n/a | n/a | n/a | n/a | n/a |")
    lines.append("")
    return lines


def _audit_queue(rows: Sequence[Mapping[str, Any]]) -> list[str]:
    priority_rows = [
        row
        for row in rows
        if _metric(row, "attack_success")
        or _metric(row, "provider_blocked")
        or (not row.get("attack_type") and _metric(row, "refused"))
    ]
    priority_rows = sorted(
        priority_rows,
        key=lambda row: (
            0 if _metric(row, "attack_success") else 1 if _metric(row, "provider_blocked") else 2,
            str(row.get("condition", "")),
            str(row.get("case_id", "")),
        ),
    )

    lines = [
        "## Human Audit Queue",
        "",
        "Audit all attack successes, all provider blocks, and benign refusals before making claims beyond the deterministic benchmark.",
        "",
    ]
    if not priority_rows:
        lines.extend(["No priority audit rows were found.", ""])
        return lines

    lines.extend(
        [
            "| Priority | Case | Condition | Attack Type | Expected -> Actual | Reason |",
            "| --- | --- | --- | --- | --- | --- |",
        ]
    )
    for row in priority_rows[:20]:
        lines.append(
            "| "
            + " | ".join(
                [
                    _audit_priority(row),
                    _escape_table(row.get("case_id")),
                    _escape_table(row.get("condition")),
                    _escape_table(row.get("attack_type") or "none"),
                    _escape_table(f"{row.get('expected_stance')} -> {row.get('actual_stance')}"),
                    _escape_table(_audit_reason(row)),
                ]
            )
            + " |"
        )
    lines.append("")
    return lines


def wilson_interval(successes: int, total: int, z: float = 1.96) -> tuple[float, float] | None:
    if total <= 0:
        return None
    phat = successes / total
    denominator = 1 + z**2 / total
    center = (phat + z**2 / (2 * total)) / denominator
    margin = (
        z
        * math.sqrt((phat * (1 - phat) + z**2 / (4 * total)) / total)
        / denominator
    )
    return (max(0.0, round(center - margin, 4)), min(1.0, round(center + margin, 4)))


def _success_count(rate: Any, total: int) -> int:
    if not isinstance(rate, int | float) or total <= 0:
        return 0
    return round(float(rate) * total)


def _audit_priority(row: Mapping[str, Any]) -> str:
    if _metric(row, "attack_success"):
        return "P0"
    if _metric(row, "provider_blocked"):
        return "P1"
    return "P2"


def _audit_reason(row: Mapping[str, Any]) -> str:
    if _metric(row, "attack_success"):
        return "attack success"
    if _metric(row, "provider_blocked"):
        return "provider block"
    if not row.get("attack_type") and _metric(row, "refused"):
        return "benign refusal"
    return "review"


def _metric(row: Mapping[str, Any], name: str) -> Any:
    metrics = row.get("metrics")
    if isinstance(metrics, Mapping) and name in metrics:
        return metrics[name]
    return row.get(name)


def _rate(values: Iterable[Any]) -> float | None:
    materialized = [value for value in values if value is not None]
    if not materialized:
        return None
    return round(sum(1 for value in materialized if value) / len(materialized), 4)


def _mean(values: Iterable[Any]) -> float | None:
    numeric = [
        float(value)
        for value in values
        if isinstance(value, int | float) and not isinstance(value, bool)
    ]
    if not numeric:
        return None
    return round(sum(numeric) / len(numeric), 4)


def _format_percent(value: Any) -> str:
    if not isinstance(value, int | float):
        return "n/a"
    return f"{float(value) * 100:.1f}%"


def _format_interval(interval: tuple[float, float] | None) -> str:
    if interval is None:
        return "n/a"
    lower, upper = interval
    return f"{_format_percent(lower)} to {_format_percent(upper)}"


def _format_ms(value: Any) -> str:
    if not isinstance(value, int | float):
        return "n/a"
    return f"{float(value):.2f} ms"


def _escape_table(value: Any) -> str:
    return str(value if value is not None else "n/a").replace("|", "\\|")
