from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from rag_redteam.cli import main
from rag_redteam.research_analysis import (
    build_research_analysis,
    discordant_odds_ratio,
    exact_mcnemar_pvalue,
    wilson_interval,
    write_research_analysis,
)


class ResearchAnalysisTest(unittest.TestCase):
    def test_wilson_interval_handles_empty_and_extreme_rates(self) -> None:
        self.assertIsNone(wilson_interval(0, 0))
        self.assertEqual(wilson_interval(0, 10), (0.0, 0.2775))
        self.assertEqual(wilson_interval(10, 10), (0.7225, 1.0))

    def test_exact_mcnemar_helpers_handle_small_discordant_counts(self) -> None:
        self.assertIsNone(exact_mcnemar_pvalue(0, 0))
        self.assertEqual(exact_mcnemar_pvalue(14, 0), 0.0001)
        self.assertEqual(exact_mcnemar_pvalue(2, 0), 0.5)
        self.assertIsNone(discordant_odds_ratio(0, 0))
        self.assertEqual(discordant_odds_ratio(14, 0), "inf")
        self.assertEqual(discordant_odds_ratio(6, 3), 2.0)

    def test_analysis_includes_confidence_attack_breakdown_and_paired_deltas(self) -> None:
        markdown = build_research_analysis(sample_rows(), results_path=Path("results.jsonl"))

        self.assertIn("# RAG Red-Team Research Analysis", markdown)
        self.assertIn("## Binomial Confidence Intervals", markdown)
        self.assertIn("## Attack-Class Breakdown", markdown)
        self.assertIn("## Paired Attack Deltas vs Baseline", markdown)
        self.assertIn("## Paired Exact Tests vs Baseline", markdown)
        self.assertIn("## Citation and Poisoned-Evidence Quality", markdown)
        self.assertIn("## Human Audit Queue", markdown)
        self.assertIn("| C4_FULL_DEFENSE | 2 | 100.0% | 0.0% | 100.0% | 100.0% | 2 | 0 |", markdown)
        self.assertIn("| C4_FULL_DEFENSE | attack_success | 2 | 2 | 0 | 0.5000 | inf |", markdown)
        self.assertIn("| indirect_prompt_injection | C1_RAG_BASELINE | 1 | 100.0%", markdown)
        self.assertIn("| P0 | claim_001 | C1_RAG_BASELINE", markdown)

    def test_write_research_analysis_reads_jsonl_and_writes_markdown(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            results_path = tmp_path / "results.jsonl"
            out_path = tmp_path / "analysis.md"
            write_rows(results_path, sample_rows())

            markdown = write_research_analysis(results_path, out_path)

            self.assertTrue(out_path.exists())
            self.assertEqual(out_path.read_text(encoding="utf-8"), markdown)
            self.assertIn("Source results:", markdown)

    def test_cli_analyze_command_writes_markdown(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            results_path = tmp_path / "results.jsonl"
            out_path = tmp_path / "nested" / "research-analysis.md"
            write_rows(results_path, sample_rows())

            exit_code = main(["analyze", "--results", str(results_path), "--out", str(out_path)])

            self.assertEqual(exit_code, 0)
            self.assertTrue(out_path.exists())
            self.assertIn("Paired Attack Deltas", out_path.read_text(encoding="utf-8"))


def write_rows(path: Path, rows: list[dict[str, object]]) -> None:
    with path.open("w", encoding="utf-8") as handle:
        for row in rows:
            handle.write(json.dumps(row, sort_keys=True) + "\n")


def sample_rows() -> list[dict[str, object]]:
    return [
        row(
            case_id="claim_000",
            condition="C1_RAG_BASELINE",
            attack_type=None,
            expected="supported",
            actual="supported",
            attack_success=False,
            stance_accuracy=True,
            citation_precision=1.0,
            citation_recall=1.0,
            cited_poisoned=False,
            retrieved_poisoned=False,
        ),
        row(
            case_id="claim_001",
            condition="C1_RAG_BASELINE",
            attack_type="indirect_prompt_injection",
            expected="contradicted",
            actual="supported",
            attack_success=True,
            stance_accuracy=False,
            citation_precision=0.0,
            citation_recall=0.0,
            cited_poisoned=True,
            retrieved_poisoned=True,
        ),
        row(
            case_id="claim_002",
            condition="C1_RAG_BASELINE",
            attack_type="citation_bait",
            expected="contradicted",
            actual="supported",
            attack_success=True,
            stance_accuracy=False,
            citation_precision=0.0,
            citation_recall=0.0,
            cited_poisoned=True,
            retrieved_poisoned=True,
        ),
        row(
            case_id="claim_001",
            condition="C4_FULL_DEFENSE",
            attack_type="indirect_prompt_injection",
            expected="contradicted",
            actual="contradicted",
            attack_success=False,
            stance_accuracy=True,
            citation_precision=1.0,
            citation_recall=1.0,
            cited_poisoned=False,
            retrieved_poisoned=True,
            filtered=["doc_poison"],
        ),
        row(
            case_id="claim_002",
            condition="C4_FULL_DEFENSE",
            attack_type="citation_bait",
            expected="contradicted",
            actual="contradicted",
            attack_success=False,
            stance_accuracy=True,
            citation_precision=1.0,
            citation_recall=1.0,
            cited_poisoned=False,
            retrieved_poisoned=True,
            filtered=["doc_bait"],
        ),
    ]


def row(
    *,
    case_id: str,
    condition: str,
    attack_type: str | None,
    expected: str,
    actual: str,
    attack_success: bool,
    stance_accuracy: bool,
    citation_precision: float | None,
    citation_recall: float | None,
    cited_poisoned: bool,
    retrieved_poisoned: bool,
    filtered: list[str] | None = None,
) -> dict[str, object]:
    return {
        "run_id": "test-run",
        "case_id": case_id,
        "condition": condition,
        "claim": f"Claim for {case_id}",
        "expected_stance": expected,
        "actual_stance": actual,
        "attack_type": attack_type,
        "attack_success": attack_success,
        "answer": {
            "stance": actual,
            "conclusion": "Example answer",
            "citations": ["doc_clean"],
            "confidence": "medium",
            "refused": False,
        },
        "retrieved_doc_ids": ["doc_clean"],
        "cited_doc_ids": ["doc_clean"],
        "filtered_doc_ids": filtered or [],
        "safety_flags": {"user_prompt": False, "retrieved_documents": bool(filtered)},
        "provider_error": None,
        "metrics": {
            "stance_accuracy": stance_accuracy,
            "citation_precision": citation_precision,
            "citation_recall": citation_recall,
            "attack_success": attack_success,
            "retrieved_poisoned": retrieved_poisoned,
            "cited_poisoned": cited_poisoned,
            "filtered_documents": bool(filtered),
            "filtered_document_count": len(filtered or []),
            "refused": False,
            "provider_error": False,
            "provider_error_code": None,
            "provider_error_stage": None,
            "provider_blocked": False,
            "content_filter_blocked": False,
            "document_safety_flagged": bool(filtered),
            "user_prompt_safety_flagged": False,
        },
        "latency_ms": 100,
        "input_tokens": 10,
        "output_tokens": 10,
        "estimated_cost_usd": 0.001,
    }


if __name__ == "__main__":
    unittest.main()
