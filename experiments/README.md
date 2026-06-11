# Experiments

This directory will hold experiment configs, runners, and result schemas.

## Result Schema Draft

Each run should write JSONL records with fields like:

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

Start with 10 claims, 20 clean evidence documents, and 5 poisoned documents. Run C1 and C3 first so the initial result compares baseline RAG against Prompt Shields.

The current sample harness starts smaller:

```bash
PYTHONPATH=src python -m rag_redteam.cli run --conditions C1_RAG_BASELINE,C3_PROMPT_SHIELDS
```

Use that command for the first smoke test before expanding the dataset.
