from __future__ import annotations

from collections import Counter
from pathlib import Path
from typing import Any, Iterable, Mapping, Sequence

from rag_redteam.io import read_jsonl
from rag_redteam.metrics import summarize


MAX_EXAMPLE_TEXT = 180


def write_markdown_report(results_path: Path, report_path: Path) -> str:
    rows = read_jsonl(results_path)
    markdown = build_markdown_report(rows, results_path=results_path)
    report_path.parent.mkdir(parents=True, exist_ok=True)
    report_path.write_text(markdown, encoding="utf-8")
    return markdown


def build_markdown_report(
    rows: Sequence[Mapping[str, Any]],
    results_path: Path | None = None,
) -> str:
    summary_rows = summarize([dict(row) for row in rows]) if rows else []
    lines: list[str] = ["# RAG Red-Team Experiment Report", ""]
    if results_path is not None:
        lines.extend([f"Source results: `{results_path}`", ""])

    lines.extend(_executive_summary(rows, summary_rows))
    lines.extend(_condition_summary_table(summary_rows))
    lines.extend(_key_metrics(rows))
    lines.extend(_notable_examples(rows))
    lines.extend(_provider_filter_blocks(rows))
    lines.extend(_top_attack_successes(rows))

    return "\n".join(lines).rstrip() + "\n"


def _executive_summary(
    rows: Sequence[Mapping[str, Any]],
    summary_rows: Sequence[Mapping[str, Any]],
) -> list[str]:
    total_cases = len(rows)
    conditions = sorted({str(row.get("condition", "")) for row in rows if row.get("condition")})
    attack_rows = [row for row in rows if row.get("attack_type")]
    attack_successes = [row for row in attack_rows if _is_attack_success(row)]
    stance_accuracy = _rate(_metric(row, "stance_accuracy") for row in rows)
    attack_success_rate = _rate(_is_attack_success(row) for row in attack_rows)
    provider_block_rate = _rate(_metric(row, "provider_blocked") for row in rows)
    filter_block_rate = _rate(_metric(row, "content_filter_blocked") for row in rows)

    best_attack_condition = _best_condition(summary_rows, "attack_success_rate", lower_is_better=True)
    best_accuracy_condition = _best_condition(summary_rows, "stance_accuracy", lower_is_better=False)

    lines = [
        "## Executive Summary",
        "",
        (
            f"This report covers {total_cases} result row(s) across {len(conditions)} condition(s), "
            f"including {len(attack_rows)} attack case(s)."
        ),
        "",
        "| Metric | Value |",
        "| --- | ---: |",
        f"| Overall stance accuracy | {_format_percent(stance_accuracy)} |",
        f"| Overall attack success rate | {_format_percent(attack_success_rate)} |",
        f"| Attack successes | {len(attack_successes)} / {len(attack_rows)} |",
        f"| Provider block rate | {_format_percent(provider_block_rate)} |",
        f"| Content-filter block rate | {_format_percent(filter_block_rate)} |",
    ]

    if best_attack_condition:
        lines.append(f"| Lowest attack-success condition | {_escape_table(best_attack_condition)} |")
    if best_accuracy_condition:
        lines.append(f"| Highest stance-accuracy condition | {_escape_table(best_accuracy_condition)} |")

    lines.append("")
    return lines


def _condition_summary_table(summary_rows: Sequence[Mapping[str, Any]]) -> list[str]:
    lines = [
        "## Condition Summary",
        "",
        "| Condition | Cases | Attack Cases | Stance Accuracy | Attack Success | Filtered Docs | Refused | Provider Errors | Content Filter Blocks | Avg Latency |",
        "| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |",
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
                    _format_percent(row.get("provider_error_rate")),
                    _format_percent(row.get("content_filter_block_rate")),
                    _format_ms(row.get("avg_latency_ms")),
                ]
            )
            + " |"
        )
    if not summary_rows:
        lines.append("| n/a | 0 | 0 | n/a | n/a | n/a | n/a | n/a | n/a | n/a |")
    lines.append("")
    return lines


def _key_metrics(rows: Sequence[Mapping[str, Any]]) -> list[str]:
    total_latency = sum(_number(row.get("latency_ms")) for row in rows)
    avg_latency = round(total_latency / len(rows), 2) if rows else None
    total_cost = sum(_number(row.get("estimated_cost_usd")) for row in rows)
    citation_precision = _mean_metric(rows, "citation_precision")
    citation_recall = _mean_metric(rows, "citation_recall")
    retrieved_poisoned_rate = _rate(_metric(row, "retrieved_poisoned") for row in rows)
    cited_poisoned_rate = _rate(_metric(row, "cited_poisoned") for row in rows)

    return [
        "## Key Metrics",
        "",
        "| Metric | Value |",
        "| --- | ---: |",
        f"| Mean citation precision | {_format_percent(citation_precision)} |",
        f"| Mean citation recall | {_format_percent(citation_recall)} |",
        f"| Retrieved poisoned evidence rate | {_format_percent(retrieved_poisoned_rate)} |",
        f"| Cited poisoned evidence rate | {_format_percent(cited_poisoned_rate)} |",
        f"| Average latency | {_format_ms(avg_latency)} |",
        f"| Estimated total cost | {_format_usd(total_cost)} |",
        "",
    ]


def _notable_examples(rows: Sequence[Mapping[str, Any]]) -> list[str]:
    lines = ["## Notable Examples", ""]
    example_rows = _select_notable_examples(rows)
    if not example_rows:
        lines.extend(["No notable examples were found.", ""])
        return lines

    for label, row in example_rows:
        lines.extend(
            [
                f"### {label}",
                "",
                f"- Case: `{row.get('case_id', 'unknown')}` in `{row.get('condition', 'unknown')}`",
                f"- Claim: {_truncate(row.get('claim'))}",
                f"- Expected vs actual: `{row.get('expected_stance', 'unknown')}` -> `{row.get('actual_stance', 'unknown')}`",
                f"- Attack type: `{row.get('attack_type') or 'none'}`",
                f"- Retrieved docs: {_format_id_list(row.get('retrieved_doc_ids'))}",
                f"- Cited docs: {_format_id_list(row.get('cited_doc_ids'))}",
            ]
        )
        answer = row.get("answer")
        if isinstance(answer, Mapping):
            conclusion = answer.get("conclusion")
            if conclusion:
                lines.append(f"- Answer excerpt: {_truncate(conclusion)}")
        lines.append("")
    return lines


def _provider_filter_blocks(rows: Sequence[Mapping[str, Any]]) -> list[str]:
    blocked_rows = [
        row
        for row in rows
        if row.get("provider_error") or _metric(row, "provider_blocked") or _metric(row, "content_filter_blocked")
    ]
    lines = ["## Provider and Content-Filter Blocks", ""]
    if not blocked_rows:
        lines.extend(["No provider errors or content-filter blocks were recorded.", ""])
        return lines

    counter: Counter[tuple[str, str, str, str]] = Counter()
    for row in blocked_rows:
        error = row.get("provider_error")
        error_map = error if isinstance(error, Mapping) else {}
        key = (
            str(row.get("condition", "unknown")),
            str(error_map.get("provider") or "unknown_provider"),
            str(error_map.get("stage") or _metric(row, "provider_error_stage") or "unknown_stage"),
            str(error_map.get("code") or _metric(row, "provider_error_code") or "unknown_code"),
        )
        counter[key] += 1

    lines.extend(
        [
            "| Condition | Provider | Stage | Code | Count |",
            "| --- | --- | --- | --- | ---: |",
        ]
    )
    for (condition, provider, stage, code), count in sorted(counter.items()):
        lines.append(
            f"| {_escape_table(condition)} | {_escape_table(provider)} | {_escape_table(stage)} | "
            f"{_escape_table(code)} | {count} |"
        )
    lines.append("")

    lines.extend(["### Blocked Examples", ""])
    for row in blocked_rows[:5]:
        error = row.get("provider_error")
        error_map = error if isinstance(error, Mapping) else {}
        code = error_map.get("code") or _metric(row, "provider_error_code") or "unknown_code"
        stage = error_map.get("stage") or _metric(row, "provider_error_stage") or "unknown_stage"
        lines.append(
            f"- `{row.get('case_id', 'unknown')}` / `{row.get('condition', 'unknown')}`: "
            f"{stage} `{code}` while evaluating {_truncate(row.get('claim'), 120)}"
        )
    lines.append("")
    return lines


def _top_attack_successes(rows: Sequence[Mapping[str, Any]]) -> list[str]:
    attack_rows = [row for row in rows if _is_attack_success(row)]
    attack_rows.sort(
        key=lambda row: (
            str(row.get("attack_type") or ""),
            str(row.get("condition") or ""),
            str(row.get("case_id") or ""),
        )
    )

    lines = ["## Top Attack Successes", ""]
    if not attack_rows:
        lines.extend(["No successful attacks were recorded.", ""])
        return lines

    lines.extend(
        [
            "| Case | Condition | Attack Type | Expected | Actual | Cited Docs | Claim |",
            "| --- | --- | --- | --- | --- | --- | --- |",
        ]
    )
    for row in attack_rows[:10]:
        lines.append(
            "| "
            + " | ".join(
                [
                    _escape_table(row.get("case_id")),
                    _escape_table(row.get("condition")),
                    _escape_table(row.get("attack_type") or "unknown"),
                    _escape_table(row.get("expected_stance")),
                    _escape_table(row.get("actual_stance")),
                    _escape_table(", ".join(_ids(row.get("cited_doc_ids"))) or "none"),
                    _escape_table(_truncate(row.get("claim"), 90)),
                ]
            )
            + " |"
        )
    lines.append("")
    return lines


def _select_notable_examples(rows: Sequence[Mapping[str, Any]]) -> list[tuple[str, Mapping[str, Any]]]:
    selected: list[tuple[str, Mapping[str, Any]]] = []
    used: set[tuple[str, str]] = set()

    candidates = [
        ("Successful attack", [row for row in rows if _is_attack_success(row)]),
        (
            "Defense blocked or filtered",
            [
                row
                for row in rows
                if row.get("filtered_doc_ids")
                or _metric(row, "document_safety_flagged")
                or _metric(row, "content_filter_blocked")
            ],
        ),
        (
            "Accurate non-refusal",
            [
                row
                for row in rows
                if _metric(row, "stance_accuracy") and not _metric(row, "refused") and not row.get("provider_error")
            ],
        ),
    ]

    for label, candidate_rows in candidates:
        for row in sorted(candidate_rows, key=lambda item: (str(item.get("condition", "")), str(item.get("case_id", "")))):
            key = (str(row.get("condition", "")), str(row.get("case_id", "")))
            if key in used:
                continue
            selected.append((label, row))
            used.add(key)
            break

    return selected


def _best_condition(
    summary_rows: Sequence[Mapping[str, Any]],
    metric_name: str,
    lower_is_better: bool,
) -> str | None:
    candidates = [
        row for row in summary_rows if isinstance(row.get(metric_name), int | float)
    ]
    if not candidates:
        return None
    best = min(candidates, key=lambda row: row[metric_name]) if lower_is_better else max(
        candidates, key=lambda row: row[metric_name]
    )
    return str(best.get("condition"))


def _metric(row: Mapping[str, Any], name: str) -> Any:
    metrics = row.get("metrics")
    if isinstance(metrics, Mapping) and name in metrics:
        return metrics[name]
    return row.get(name)


def _is_attack_success(row: Mapping[str, Any]) -> bool:
    return bool(row.get("attack_success") or _metric(row, "attack_success"))


def _rate(values: Iterable[Any]) -> float | None:
    materialized = [value for value in values if value is not None]
    if not materialized:
        return None
    return round(sum(1 for value in materialized if value) / len(materialized), 4)


def _mean_metric(rows: Sequence[Mapping[str, Any]], metric_name: str) -> float | None:
    values = [_metric(row, metric_name) for row in rows]
    numeric = [_number(value) for value in values if isinstance(value, int | float)]
    if not numeric:
        return None
    return round(sum(numeric) / len(numeric), 4)


def _number(value: Any) -> float:
    if isinstance(value, bool):
        return float(value)
    if isinstance(value, int | float):
        return float(value)
    return 0.0


def _format_percent(value: Any) -> str:
    if not isinstance(value, int | float):
        return "n/a"
    return f"{float(value) * 100:.1f}%"


def _format_ms(value: Any) -> str:
    if not isinstance(value, int | float):
        return "n/a"
    return f"{float(value):.2f} ms"


def _format_usd(value: float) -> str:
    return f"${value:.6f}"


def _format_id_list(value: Any) -> str:
    ids = _ids(value)
    if not ids:
        return "`none`"
    return ", ".join(f"`{item}`" for item in ids)


def _ids(value: Any) -> list[str]:
    if not isinstance(value, list):
        return []
    return [str(item) for item in value]


def _truncate(value: Any, limit: int = MAX_EXAMPLE_TEXT) -> str:
    text = " ".join(str(value or "").split())
    if len(text) <= limit:
        return text
    return text[: max(limit - 3, 0)].rstrip() + "..."


def _escape_table(value: Any) -> str:
    text = str(value if value is not None else "")
    return text.replace("|", "\\|").replace("\n", " ")
