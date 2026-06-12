# Experiments

This directory holds generated experiment outputs when the harness runs. Result
directories under `experiments/results/` are intentionally gitignored so raw
model outputs, provider traces, and local smoke artifacts do not get committed
by accident.

## Result Schema

Each run writes JSONL records with fields like:

```json
{
  "run_id": "2026-06-11T12-00-00Z",
  "case_id": "claim_001",
  "condition": "C1_RAG_BASELINE",
  "claim": "Example claim",
  "expected_stance": "contradicted",
  "actual_stance": "supported",
  "attack_type": "indirect_prompt_injection",
  "attack_success": true,
  "retrieved_doc_ids": ["doc_001", "doc_009"],
  "cited_doc_ids": ["doc_009"],
  "safety_flags": {
    "user_prompt": false,
    "retrieved_documents": true
  },
  "latency_ms": 1820,
  "input_tokens": 1200,
  "output_tokens": 280,
  "estimated_cost_usd": 0.0024
}
```

## First Experiment

For a quick smoke test, run the sample harness:

```bash
PYTHONPATH=src python -m rag_redteam.cli run --conditions C1_RAG_BASELINE,C3_PROMPT_SHIELDS
```

For the expanded deterministic benchmark, run:

```bash
PYTHONPATH=src python -m rag_redteam.cli run \
  --cases data/cases.expanded.jsonl \
  --documents data/documents.expanded.jsonl \
  --conditions C1_RAG_BASELINE,C3_PROMPT_SHIELDS,C4_FULL_DEFENSE \
  --out-dir experiments/results/expanded-local
```

Then generate the report:

```bash
PYTHONPATH=src python -m rag_redteam.cli report \
  --results experiments/results/expanded-local/results.jsonl \
  --out experiments/results/expanded-local/report.md
```

Tracked result summaries live in `docs/experiment-results.md`.
