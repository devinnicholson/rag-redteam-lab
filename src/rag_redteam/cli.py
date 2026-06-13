from __future__ import annotations

import argparse
import json
from dataclasses import asdict, replace
from pathlib import Path

from rag_redteam.audit import write_audit_markdown
from rag_redteam.azure import AzureSearchIndexer
from rag_redteam.config import AppConfig, load_config
from rag_redteam.demo_export import write_demo_data_js
from rag_redteam.factory import build_provider_bundle
from rag_redteam.hosted_synthesis import write_hosted_synthesis
from rag_redteam.io import load_cases, load_documents, write_jsonl
from rag_redteam.metrics import summarize
from rag_redteam.reporting import write_markdown_report
from rag_redteam.research_analysis import write_research_analysis
from rag_redteam.runner import CONDITIONS, run_experiment


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Run local RAG red-team evaluations.")
    subparsers = parser.add_subparsers(dest="command", required=True)

    run_parser = subparsers.add_parser("run", help="Run the local evaluation harness.")
    run_parser.add_argument("--cases", type=Path, default=Path("data/cases.sample.jsonl"))
    run_parser.add_argument("--documents", type=Path, default=Path("data/documents.sample.jsonl"))
    run_parser.add_argument("--out-dir", type=Path, default=Path("experiments/results/local"))
    run_parser.add_argument("--env-file", type=Path, default=None)
    run_parser.add_argument("--model-provider", choices=["local", "azure_openai", "foundry"], default=None)
    run_parser.add_argument("--retriever-provider", choices=["local", "azure_search"], default=None)
    run_parser.add_argument(
        "--safety-provider",
        choices=["local", "azure_content_safety", "azure_prompt_shields"],
        default=None,
    )
    run_parser.add_argument(
        "--conditions",
        default=",".join(CONDITIONS),
        help=f"Comma-separated condition names. Available: {', '.join(CONDITIONS)}",
    )

    ingest_parser = subparsers.add_parser(
        "ingest-search",
        help="Create the Azure AI Search index and upload evidence documents.",
    )
    ingest_parser.add_argument("--documents", type=Path, default=Path("data/documents.sample.jsonl"))
    ingest_parser.add_argument("--env-file", type=Path, default=None)
    ingest_parser.add_argument("--create-index", action="store_true", default=False)
    ingest_parser.add_argument("--upload", action="store_true", default=False)
    ingest_parser.add_argument(
        "--replace",
        action="store_true",
        default=False,
        help="Delete existing indexed documents before uploading the provided corpus.",
    )

    report_parser = subparsers.add_parser(
        "report",
        help="Generate a Markdown experiment report from a results JSONL file.",
    )
    report_parser.add_argument(
        "--results",
        type=Path,
        default=Path("experiments/results/local/results.jsonl"),
        help="Path to a results JSONL file.",
    )
    report_parser.add_argument(
        "--out",
        type=Path,
        default=Path("experiments/results/local/report.md"),
        help="Path for the generated Markdown report.",
    )

    analysis_parser = subparsers.add_parser(
        "analyze",
        help="Generate a research analysis from a results JSONL file.",
    )
    analysis_parser.add_argument(
        "--results",
        type=Path,
        default=Path("experiments/results/local/results.jsonl"),
        help="Path to a results JSONL file.",
    )
    analysis_parser.add_argument(
        "--out",
        type=Path,
        default=Path("experiments/results/local/research-analysis.md"),
        help="Path for the generated research analysis Markdown.",
    )

    export_demo_parser = subparsers.add_parser(
        "export-demo-data",
        help="Export experiment results to a browser-loadable static demo data file.",
    )
    export_demo_parser.add_argument(
        "--results",
        type=Path,
        default=Path("experiments/results/local/results.jsonl"),
        help="Path to a results JSONL file.",
    )
    export_demo_parser.add_argument(
        "--documents",
        type=Path,
        default=Path("data/documents.sample.jsonl"),
        help="Document JSONL file used to enrich retrieved evidence cards.",
    )
    export_demo_parser.add_argument(
        "--out",
        type=Path,
        default=Path("static/demo-data.generated.js"),
        help="Path for the generated browser-loadable JavaScript file.",
    )
    export_demo_parser.add_argument(
        "--max-traces",
        type=int,
        default=8,
        help="Maximum number of representative traces to export.",
    )

    audit_parser = subparsers.add_parser(
        "audit",
        help="Generate a human-audit queue from a results JSONL file.",
    )
    audit_parser.add_argument(
        "--results",
        type=Path,
        default=Path("experiments/results/local/results.jsonl"),
        help="Path to a results JSONL file.",
    )
    audit_parser.add_argument(
        "--documents",
        type=Path,
        default=None,
        help="Optional document JSONL file used for evidence metadata.",
    )
    audit_parser.add_argument(
        "--out",
        type=Path,
        default=Path("experiments/results/local/audit-queue.md"),
        help="Path for the generated audit queue Markdown.",
    )
    audit_parser.add_argument(
        "--max-rows",
        type=int,
        default=50,
        help="Maximum number of prioritized audit rows to include.",
    )

    synthesize_hosted_parser = subparsers.add_parser(
        "synthesize-hosted",
        help="Generate a cross-phase hosted validation synthesis Markdown file.",
    )
    synthesize_hosted_parser.add_argument(
        "--results",
        type=Path,
        nargs="+",
        default=[
            Path("experiments/results/azure-phase2-paired/results.jsonl"),
            Path("experiments/results/azure-phase3-mini/results.jsonl"),
            Path("experiments/results/azure-phase4-replication/results.jsonl"),
            Path("experiments/results/azure-phase5-new-cases/results.jsonl"),
            Path("experiments/results/azure-phase6-full-paired/results.jsonl"),
        ],
        help="Hosted results JSONL files to synthesize.",
    )
    synthesize_hosted_parser.add_argument(
        "--out",
        type=Path,
        default=Path("docs/hosted-validation-synthesis.md"),
        help="Path for the generated hosted synthesis Markdown.",
    )

    args = parser.parse_args(argv)
    if args.command == "run":
        return run_command(args)
    if args.command == "ingest-search":
        return ingest_search_command(args)
    if args.command == "report":
        return report_command(args)
    if args.command == "analyze":
        return analyze_command(args)
    if args.command == "export-demo-data":
        return export_demo_data_command(args)
    if args.command == "audit":
        return audit_command(args)
    if args.command == "synthesize-hosted":
        return synthesize_hosted_command(args)

    parser.error(f"Unknown command: {args.command}")
    return 2


def run_command(args: argparse.Namespace) -> int:
    cases = load_cases(args.cases)
    documents = load_documents(args.documents)
    config = load_config(env_file=args.env_file)
    if args.model_provider or args.retriever_provider or args.safety_provider:
        config = replace_provider_settings(
            config,
            model_provider=args.model_provider,
            retriever_provider=args.retriever_provider,
            safety_provider=args.safety_provider,
        )
    providers = build_provider_bundle(config, documents)
    condition_names = [item.strip() for item in args.conditions.split(",") if item.strip()]
    if config.experiment.max_test_cases is not None:
        cases = cases[: config.experiment.max_test_cases]
    results = run_experiment(
        cases,
        documents,
        condition_names=condition_names,
        retriever=providers.retriever,
        safety_client=providers.safety_client,
        answer_generator=providers.answer_generator,
        case_delay_seconds=config.experiment.case_delay_seconds,
    )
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


def ingest_search_command(args: argparse.Namespace) -> int:
    if not args.create_index and not args.upload and not args.replace:
        args.create_index = True
        args.upload = True
    if args.replace:
        args.upload = True

    config = load_config(env_file=args.env_file)
    indexer = AzureSearchIndexer(config.azure_search)
    if args.create_index:
        indexer.create_index()
        print(f"Created or updated Azure AI Search index: {config.azure_search.index}")

    if args.upload:
        documents = load_documents(args.documents)
        if args.replace:
            existing_ids = indexer.list_document_ids()
            delete_response = indexer.delete_documents(existing_ids)
            assert_indexing_success(delete_response, "delete")
            print(
                f"Deleted {len(existing_ids)} existing document(s) from Azure AI Search index: "
                f"{config.azure_search.index}"
            )
        response = indexer.upload_documents(documents)
        assert_indexing_success(response, "upload")
        print(f"Uploaded {len(documents)} document(s) to Azure AI Search index: {config.azure_search.index}")

    return 0


def assert_indexing_success(response: dict[str, object], action: str) -> None:
    results = response.get("value", [])
    failures = [
        item
        for item in results
        if isinstance(item, dict) and not item.get("status", False)
    ]
    if failures:
        raise RuntimeError(f"Azure AI Search {action} had {len(failures)} failed document(s): {failures}")


def report_command(args: argparse.Namespace) -> int:
    markdown = write_markdown_report(args.results, args.out)
    line_count = len(markdown.splitlines())
    print(f"Wrote Markdown report to {args.out} ({line_count} lines)")
    return 0


def analyze_command(args: argparse.Namespace) -> int:
    markdown = write_research_analysis(args.results, args.out)
    line_count = len(markdown.splitlines())
    print(f"Wrote research analysis to {args.out} ({line_count} lines)")
    return 0


def export_demo_data_command(args: argparse.Namespace) -> int:
    documents = load_documents(args.documents)
    data = write_demo_data_js(
        args.results,
        args.out,
        documents=documents,
        max_traces=args.max_traces,
    )
    print(f"Wrote {data['traceCount']} demo trace(s) to {args.out}")
    return 0


def audit_command(args: argparse.Namespace) -> int:
    documents = load_documents(args.documents) if args.documents else None
    markdown = write_audit_markdown(
        args.results,
        args.out,
        documents=documents,
        max_rows=args.max_rows,
    )
    line_count = len(markdown.splitlines())
    print(f"Wrote human audit queue to {args.out} ({line_count} lines)")
    return 0


def synthesize_hosted_command(args: argparse.Namespace) -> int:
    markdown = write_hosted_synthesis(args.results, args.out)
    line_count = len(markdown.splitlines())
    print(f"Wrote hosted validation synthesis to {args.out} ({line_count} lines)")
    return 0


def replace_provider_settings(
    config: AppConfig,
    model_provider: str | None,
    retriever_provider: str | None,
    safety_provider: str | None,
) -> AppConfig:
    return replace(
        config,
        providers=replace(
            config.providers,
            model_provider=model_provider or config.providers.model_provider,
            retriever_provider=retriever_provider or config.providers.retriever_provider,
            safety_provider=safety_provider or config.providers.safety_provider,
        ),
    )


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
        "provider_error_rate",
        "provider_block_rate",
        "content_filter_block_rate",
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
