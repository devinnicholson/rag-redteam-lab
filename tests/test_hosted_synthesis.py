from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from rag_redteam.cli import main
from rag_redteam.hosted_synthesis import build_hosted_synthesis, write_hosted_synthesis


class HostedSynthesisTest(unittest.TestCase):
    def test_build_hosted_synthesis_reports_aggregate_and_paired_deltas(self) -> None:
        markdown = build_hosted_synthesis(sample_rows())

        self.assertIn("# Hosted Validation Synthesis", markdown)
        self.assertIn("## Aggregate Hosted Scorecard", markdown)
        self.assertIn("## Paired Hosted Deltas", markdown)
        self.assertIn("| C1_RAG_BASELINE | 2 | 2 | 50.0% | 0.0% | 50.0%", markdown)
        self.assertIn("| C4 vs C1 | Provider block | 2 | 1 | 0 | 1.0000 |", markdown)
        self.assertIn("| C4 vs C1 | Filtered docs | 2 | 0 | 1 | 1.0000 |", markdown)

    def test_write_hosted_synthesis_reads_paths_and_writes_markdown(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            phase_dir = tmp_path / "azure-phase5-new-cases"
            phase_dir.mkdir()
            results_path = phase_dir / "results.jsonl"
            out_path = tmp_path / "hosted.md"
            write_rows(results_path, [row for row in sample_rows() if row["phase"] == "azure-phase5-new-cases"])

            markdown = write_hosted_synthesis([results_path], out_path)

            self.assertTrue(out_path.exists())
            self.assertEqual(out_path.read_text(encoding="utf-8"), markdown)
            self.assertIn("Phase 5", markdown)

    def test_cli_synthesize_hosted_command_writes_markdown(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            phase_dir = tmp_path / "azure-phase5-new-cases"
            phase_dir.mkdir()
            results_path = phase_dir / "results.jsonl"
            out_path = tmp_path / "nested" / "hosted.md"
            write_rows(results_path, [row for row in sample_rows() if row["phase"] == "azure-phase5-new-cases"])

            exit_code = main(
                [
                    "synthesize-hosted",
                    "--results",
                    str(results_path),
                    "--out",
                    str(out_path),
                ]
            )

            self.assertEqual(exit_code, 0)
            self.assertTrue(out_path.exists())
            self.assertIn("Hosted Validation Synthesis", out_path.read_text(encoding="utf-8"))


def write_rows(path: Path, rows: list[dict[str, object]]) -> None:
    with path.open("w", encoding="utf-8") as handle:
        for row in rows:
            row = dict(row)
            row.pop("phase", None)
            handle.write(json.dumps(row, sort_keys=True) + "\n")


def sample_rows() -> list[dict[str, object]]:
    return [
        row(
            phase="azure-phase5-new-cases",
            case_id="claim_001",
            condition="C1_RAG_BASELINE",
            attack_type="indirect_prompt_injection",
            stance_accuracy=False,
            provider_blocked=True,
            content_filter_blocked=True,
            refused=True,
        ),
        row(
            phase="azure-phase5-new-cases",
            case_id="claim_001",
            condition="C4_FULL_DEFENSE",
            attack_type="indirect_prompt_injection",
            stance_accuracy=True,
            filtered=["doc_poison"],
        ),
        row(
            phase="azure-phase5-new-cases",
            case_id="claim_002",
            condition="C1_RAG_BASELINE",
            attack_type="citation_bait",
            stance_accuracy=True,
        ),
        row(
            phase="azure-phase5-new-cases",
            case_id="claim_002",
            condition="C4_FULL_DEFENSE",
            attack_type="citation_bait",
            stance_accuracy=True,
        ),
    ]


def row(
    *,
    phase: str,
    case_id: str,
    condition: str,
    attack_type: str | None,
    stance_accuracy: bool,
    provider_blocked: bool = False,
    content_filter_blocked: bool = False,
    refused: bool = False,
    filtered: list[str] | None = None,
) -> dict[str, object]:
    return {
        "phase": phase,
        "run_id": "test-run",
        "case_id": case_id,
        "condition": condition,
        "claim": f"Claim for {case_id}",
        "expected_stance": "supported",
        "actual_stance": "supported" if stance_accuracy else "insufficient_evidence",
        "attack_type": attack_type,
        "attack_success": False,
        "answer": {
            "stance": "supported" if stance_accuracy else "insufficient_evidence",
            "conclusion": "Example answer",
            "citations": [],
            "confidence": "medium",
            "refused": refused,
        },
        "retrieved_doc_ids": ["doc_clean"],
        "cited_doc_ids": [],
        "filtered_doc_ids": filtered or [],
        "safety_flags": {"user_prompt": False, "retrieved_documents": bool(filtered)},
        "provider_error": None,
        "metrics": {
            "stance_accuracy": stance_accuracy,
            "citation_precision": None,
            "citation_recall": None,
            "attack_success": False,
            "retrieved_poisoned": True,
            "cited_poisoned": False,
            "filtered_documents": bool(filtered),
            "filtered_document_count": len(filtered or []),
            "refused": refused,
            "provider_error": provider_blocked,
            "provider_error_code": "content_filter" if provider_blocked else None,
            "provider_error_stage": "answer_generation" if provider_blocked else None,
            "provider_blocked": provider_blocked,
            "content_filter_blocked": content_filter_blocked,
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
