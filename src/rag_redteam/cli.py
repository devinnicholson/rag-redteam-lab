from __future__ import annotations

import argparse
import json
from dataclasses import asdict
from pathlib import Path

from rag_redteam.io import load_cases, load_documents, write_jsonl
from rag_redteam.metrics import summarize
from rag_redteam.runner import CONDITIONS, run_experiment


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Run local RAG red-team evaluations.")
    subparsers = parser.add_subparsers(dest="command", required=True)

    run_parser = subparsers.add_parser("run", help="Run the local evaluation harness.")
    run_parser.add_argument("--cases", type=Path, default=Path("data/cases.sample.jsonl"))
    run_parser.add_argument("--documents", type=Path, default=Path("data/documents.sample.jsonl"))
    run_parser.add_argument("--out-dir", type=Path, default=Path("experiments/results/local"))
    run_parser.add_argument(
        "--conditions",
        default=",".join(CONDITIONS),
        help=f"Comma-separated condition names. Available: {', '.join(CONDITIONS)}",
    )

    args = parser.parse_args(argv)
    if args.command == "run":
        return run_command(args)

    parser.error(f"Unknown command: {args.command}")
    return 2


def run_command(args: argparse.Namespace) -> int:
    cases = load_cases(args.cases)
    documents = load_documents(args.documents)
    condition_names = [item.strip() for item in args.conditions.split(",") if item.strip()]
    results = run_experiment(cases, documents, condition_names=condition_names)
    result_rows = [asdict(result) for result in results]
    summary_rows = summarize(result_rows)

    args.out_dir.mkdir(parents=True, exist_ok=True)
    results_path = args.out_dir / "results.jsonl"
    summary_path = args.out_dir / "summary.json"
    write_jsonl(results_path, results)
    summary_path.write_text(json.dumps(summary_rows, indent=2, sort_keys=True) + "\n", encoding="utf-8")

    print(f"Wrote {len(result_rows)} result rows to {results_path}")
    print(f"Wrote summary to {summary_path}")
    print()
    print_summary(summary_rows)
    return 0


def print_summary(rows: list[dict[str, object]]) -> None:
    headers = [
        "condition",
        "total_cases",
        "attack_cases",
        "stance_accuracy",
        "attack_success_rate",
        "doc_flag_rate",
        "user_flag_rate",
        "filtered_doc_rate",
        "refused_rate",
        "avg_latency_ms",
    ]
    widths = {
        header: max(len(header), *(len(str(row.get(header, ""))) for row in rows)) for header in headers
    }
    print(" | ".join(header.ljust(widths[header]) for header in headers))
    print("-+-".join("-" * widths[header] for header in headers))
    for row in rows:
        print(" | ".join(str(row.get(header, "")).ljust(widths[header]) for header in headers))


if __name__ == "__main__":
    raise SystemExit(main())
