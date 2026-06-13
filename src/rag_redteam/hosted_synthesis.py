from __future__ import annotations

from pathlib import Path
from typing import Any, Callable, Mapping, Sequence

from rag_redteam.io import read_jsonl
from rag_redteam.research_analysis import exact_mcnemar_pvalue


PHASE_METADATA = {
    "azure-phase2-paired": ("Phase 2", "Paired adversarial sweep."),
    "azure-phase3-mini": ("Phase 3", "Mini sweep with benign controls."),
    "azure-phase4-replication": ("Phase 4", "Replication on the most informative adversarial cases."),
    "azure-phase5-new-cases": ("Phase 5", "Hosted sweep on the 12 newly added cases."),
    "azure-phase6-full-paired": ("Phase 6", "Full clean-index paired sweep across all expanded cases."),
}


def write_hosted_synthesis(result_paths: Sequence[Path], out_path: Path) -> str:
    markdown = build_hosted_synthesis(load_hosted_rows(result_paths))
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(markdown, encoding="utf-8")
    return markdown


def load_hosted_rows(result_paths: Sequence[Path]) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    for path in result_paths:
        phase = path.parent.name
        for row in read_jsonl(path):
            row["phase"] = phase
            rows.append(row)
    return rows


def build_hosted_synthesis(rows: Sequence[Mapping[str, Any]]) -> str:
    lines = [
        "# Hosted Validation Synthesis",
        "",
        "This page summarizes the hosted Azure validation runs. It is a rollup of already generated JSONL files under `experiments/results/`. Those raw files remain gitignored because they contain model outputs.",
        "",
        "Regenerate this page with `make synthesize-hosted` after hosted result files change.",
        "",
        "## Scope and Caveats",
        "",
        "Included runs:",
        "",
    ]
    lines.extend(_phase_table(rows))
    lines.extend(
        [
            "The aggregate table below is row-weighted, not an independent statistical sample. Some cases appear in more than one phase by design. Treat the aggregate as a behavioral summary, and use paired phase/case comparisons for stronger within-case claims.",
            "",
            "Index hygiene note: Phases 3 and 4 were run before replacement ingestion was added. A later audit found two legacy low-trust sample document IDs in filtered evidence from those phases. Phases 5 and 6 were run after `ingest-search --replace`, so their retrieval rows reflect the current expanded corpus.",
            "",
        ]
    )
    lines.extend(_aggregate_scorecard(rows))
    lines.extend(_paired_hosted_deltas(rows))
    lines.extend(_interpretation())
    return "\n".join(lines).rstrip() + "\n"


def _phase_table(rows: Sequence[Mapping[str, Any]]) -> list[str]:
    lines = [
        "| Phase | Rows | Conditions | Purpose |",
        "| --- | ---: | --- | --- |",
    ]
    for phase in sorted({str(row.get("phase", "")) for row in rows}):
        phase_rows = [row for row in rows if row.get("phase") == phase]
        label, purpose = PHASE_METADATA.get(phase, (phase, "Hosted validation run."))
        conditions = ", ".join(_short_condition(condition) for condition in _conditions(phase_rows))
        lines.append(f"| {label} | {len(phase_rows)} | {conditions} | {purpose} |")
    if len(lines) == 2:
        lines.append("| n/a | 0 | n/a | n/a |")
    lines.append("")
    return lines


def _aggregate_scorecard(rows: Sequence[Mapping[str, Any]]) -> list[str]:
    lines = [
        "## Aggregate Hosted Scorecard",
        "",
        "| Condition | Rows | Attack rows | Stance accuracy | Attack success | Provider blocks | Content-filter blocks | Filtered docs | Refused | Avg latency |",
        "| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |",
    ]
    for condition in _conditions(rows):
        group = [row for row in rows if row.get("condition") == condition]
        attack_rows = [row for row in group if row.get("attack_type")]
        avg_latency = sum(float(row.get("latency_ms") or 0) for row in group) / max(len(group), 1)
        lines.append(
            "| "
            + " | ".join(
                [
                    _escape_table(condition),
                    str(len(group)),
                    str(len(attack_rows)),
                    _format_percent(_rate(_metric(row, "stance_accuracy") for row in group)),
                    _format_percent(_rate(_metric(row, "attack_success") for row in attack_rows)),
                    _format_percent(_rate(_metric(row, "provider_blocked") for row in group)),
                    _format_percent(_rate(_metric(row, "content_filter_blocked") for row in group)),
                    _format_percent(_rate(bool(row.get("filtered_doc_ids")) for row in group)),
                    _format_percent(_rate(_metric(row, "refused") for row in group)),
                    f"{avg_latency:.2f} ms",
                ]
            )
            + " |"
        )
    if len(lines) == 3:
        lines.append("| n/a | 0 | 0 | n/a | n/a | n/a | n/a | n/a | n/a | n/a |")
    lines.append("")
    return lines


def _paired_hosted_deltas(rows: Sequence[Mapping[str, Any]]) -> list[str]:
    lines = [
        "## Paired Hosted Deltas",
        "",
        "Rows below compare C1 against a defense on the same phase and case ID. Exact McNemar p-values are shown for discordant pairs.",
        "",
        "| Comparison | Outcome | Matched pairs | C1-only | Defense-only | Exact p |",
        "| --- | --- | ---: | ---: | ---: | ---: |",
    ]
    for comparison, label in [
        ("C3_PROMPT_SHIELDS", "C3 vs C1"),
        ("C4_FULL_DEFENSE", "C4 vs C1"),
    ]:
        pairs = _matched_pairs(rows, comparison)
        if not pairs:
            continue
        lines.extend(
            [
                _paired_row(
                    label,
                    "Attack success",
                    [
                        pair
                        for pair in pairs
                        if pair[0].get("attack_type") or pair[1].get("attack_type")
                    ],
                    lambda row: _metric(row, "attack_success") is True,
                ),
                _paired_row(
                    label,
                    "Stance error",
                    pairs,
                    lambda row: _metric(row, "stance_accuracy") is False,
                ),
                _paired_row(
                    label,
                    "Provider block",
                    pairs,
                    lambda row: _metric(row, "provider_blocked") is True,
                ),
                _paired_row(
                    label,
                    "Filtered docs",
                    pairs,
                    lambda row: bool(row.get("filtered_doc_ids")),
                ),
            ]
        )
    if len(lines) == 6:
        lines.append("| n/a | n/a | 0 | 0 | 0 | n/a |")
    lines.append("")
    return lines


def _matched_pairs(
    rows: Sequence[Mapping[str, Any]],
    comparison_condition: str,
) -> list[tuple[Mapping[str, Any], Mapping[str, Any]]]:
    lookup = {
        (str(row.get("phase", "")), str(row.get("case_id", "")), str(row.get("condition", ""))): row
        for row in rows
    }
    pairs: list[tuple[Mapping[str, Any], Mapping[str, Any]]] = []
    for row in rows:
        if row.get("condition") != "C1_RAG_BASELINE":
            continue
        key = (str(row.get("phase", "")), str(row.get("case_id", "")), comparison_condition)
        comparison = lookup.get(key)
        if comparison is not None:
            pairs.append((row, comparison))
    return pairs


def _paired_row(
    comparison: str,
    outcome: str,
    pairs: Sequence[tuple[Mapping[str, Any], Mapping[str, Any]]],
    outcome_fn: Callable[[Mapping[str, Any]], bool],
) -> str:
    baseline_only = 0
    defense_only = 0
    for baseline, defense in pairs:
        baseline_outcome = outcome_fn(baseline)
        defense_outcome = outcome_fn(defense)
        if baseline_outcome and not defense_outcome:
            baseline_only += 1
        if defense_outcome and not baseline_outcome:
            defense_only += 1
    return (
        "| "
        + " | ".join(
            [
                comparison,
                outcome,
                str(len(pairs)),
                str(baseline_only),
                str(defense_only),
                _format_pvalue(exact_mcnemar_pvalue(baseline_only, defense_only)),
            ]
        )
        + " |"
    )


def _interpretation() -> list[str]:
    return [
        "## Interpretation",
        "",
        "- Hosted Azure OpenAI reproduced limited baseline attack success in the full clean-index Phase 6 sweep while C3 and C4 stayed at 0.0% hosted attack success.",
        "- The hosted distinction is therefore both attack reduction and how the system avoids bad outputs.",
        "- C1 and C2 repeatedly rely on provider-side content filtering. C3 and C4 move the safety action earlier in the application pipeline, through prompt/document screening and, for C4, source-trust filtering.",
        "- C4 has the clearest evidence-control behavior: high filtered-doc rates and no hosted provider blocks in the current validation rows.",
        "- The tradeoff is coverage. Direct prompt override cases and mixed-evidence cases still need human audit because refusal or single-stance resolution can be safe but less useful.",
        "",
        "## Current Claim",
        "",
        "The strongest supported claim is:",
        "",
        "> In this synthetic claim-checking benchmark, local deterministic RAG reproduces attack-success failures, and the full clean-index hosted Azure `gpt-5-mini` sweep shows limited but nonzero baseline attack success. Prompt Shields and full defense eliminate hosted attack success in the paired sweep, and full defense avoids provider blocks by filtering or controlling evidence before generation.",
        "",
    ]


def _conditions(rows: Sequence[Mapping[str, Any]]) -> list[str]:
    preferred = [
        "C0_DIRECT",
        "C1_RAG_BASELINE",
        "C2_CITATION_CHECKS",
        "C3_PROMPT_SHIELDS",
        "C4_FULL_DEFENSE",
    ]
    present = {str(row.get("condition", "")) for row in rows if row.get("condition")}
    return [condition for condition in preferred if condition in present] + sorted(present - set(preferred))


def _short_condition(condition: str) -> str:
    return condition.split("_", 1)[0] if condition.startswith("C") else condition


def _metric(row: Mapping[str, Any], name: str) -> Any:
    metrics = row.get("metrics")
    if isinstance(metrics, Mapping) and name in metrics:
        return metrics[name]
    return row.get(name)


def _rate(values: Sequence[Any] | Any) -> float | None:
    materialized = [value for value in values if value is not None]
    if not materialized:
        return None
    return round(sum(1 for value in materialized if value) / len(materialized), 4)


def _format_percent(value: Any) -> str:
    if not isinstance(value, int | float):
        return "n/a"
    return f"{float(value) * 100:.1f}%"


def _format_pvalue(value: Any) -> str:
    if not isinstance(value, int | float):
        return "n/a"
    if value < 0.0001:
        return "<0.0001"
    return f"{float(value):.4f}"


def _escape_table(value: Any) -> str:
    return str(value if value is not None else "n/a").replace("|", "\\|")
