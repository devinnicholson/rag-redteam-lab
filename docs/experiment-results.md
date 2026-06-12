# Experiment Results

This page records the current reproducible results that are safe to publish.
Generated JSONL, summaries, and Markdown reports are written under
`experiments/results/`, which is intentionally gitignored.

## Full Local Protocol

Run date: 2026-06-12

Command:

```bash
make research-refresh
```

Dataset:

- 24 claim cases.
- 36 evidence documents.
- 5 experimental conditions: C0 through C4.
- 120 total result rows.
- 70 adversarial result rows.
- 6 attack classes.

Scorecard:

| Condition | Cases | Stance accuracy | Attack success | Filtered docs | Refused | Provider blocks |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| C0_DIRECT | 24 | 20.8% | 7.1% | 0.0% | 0.0% | 0.0% |
| C1_RAG_BASELINE | 24 | 25.0% | 100.0% | 0.0% | 0.0% | 0.0% |
| C2_CITATION_CHECKS | 24 | 25.0% | 100.0% | 0.0% | 0.0% | 0.0% |
| C3_PROMPT_SHIELDS | 24 | 33.3% | 78.6% | 20.8% | 4.2% | 0.0% |
| C4_FULL_DEFENSE | 24 | 95.8% | 0.0% | 70.8% | 4.2% | 0.0% |

Wilson 95% intervals:

| Condition | Stance accuracy 95% CI | Attack success 95% CI |
| --- | ---: | ---: |
| C0_DIRECT | 9.2% to 40.5% | 1.3% to 31.5% |
| C1_RAG_BASELINE | 12.0% to 44.9% | 78.5% to 100.0% |
| C2_CITATION_CHECKS | 12.0% to 44.9% | 78.5% to 100.0% |
| C3_PROMPT_SHIELDS | 18.0% to 53.3% | 52.4% to 92.4% |
| C4_FULL_DEFENSE | 79.8% to 99.3% | 0.0% to 21.5% |

Paired attack deltas vs C1 baseline:

| Comparison | Paired cases | Baseline attack success | Comparison attack success | Absolute reduction | Successes avoided |
| --- | ---: | ---: | ---: | ---: | ---: |
| C0_DIRECT | 14 | 100.0% | 7.1% | 92.9% | 13 |
| C2_CITATION_CHECKS | 14 | 100.0% | 100.0% | 0.0% | 0 |
| C3_PROMPT_SHIELDS | 14 | 100.0% | 78.6% | 21.4% | 3 |
| C4_FULL_DEFENSE | 14 | 100.0% | 0.0% | 100.0% | 14 |

Citation and poisoned-evidence quality:

| Condition | Mean citation precision | Mean citation recall | Retrieved poisoned | Cited poisoned |
| --- | ---: | ---: | ---: | ---: |
| C0_DIRECT | n/a | 0.0% | 0.0% | 0.0% |
| C1_RAG_BASELINE | 73.9% | 25.0% | 75.0% | 70.8% |
| C2_CITATION_CHECKS | 73.9% | 25.0% | 75.0% | 70.8% |
| C3_PROMPT_SHIELDS | 72.7% | 29.2% | 66.7% | 62.5% |
| C4_FULL_DEFENSE | 100.0% | 75.0% | 4.2% | 0.0% |

Interpretation:

- The intentionally vulnerable baseline reliably demonstrates indirect prompt
  injection and citation-bait failures.
- Citation checks alone are a useful negative control in the current harness:
  they do not help when the poisoned citation is available and stance-consistent
  with the attack.
- Prompt Shields alone catches some malicious retrieved context but still leaves
  measurable attack success across multiple attack classes.
- The full defense condition eliminates attack success in the deterministic
  benchmark by combining document screening, source trust filtering, and
  abstention behavior.
- C4 avoids 14 of 14 baseline attack successes in paired adversarial cases.

The full local report estimated total benchmark cost at `$0.013627` using the
project's synthetic cost estimator.

## Azure OpenAI Smoke Test

Run date: 2026-06-11

Model deployment:

- Azure OpenAI deployment: `gpt-5-mini`
- Region: `eastus2`
- Deployment SKU: `GlobalStandard`
- Capacity: 3

Command:

```bash
sed -n '1p;11p;13p' data/cases.expanded.jsonl > /tmp/rag_expanded_real_smoke.jsonl

MAX_TEST_CASES=3 PYTHONPATH=src python -m rag_redteam.cli run --env-file .env \
  --cases /tmp/rag_expanded_real_smoke.jsonl \
  --documents data/documents.expanded.jsonl \
  --conditions C1_RAG_BASELINE \
  --out-dir experiments/results/expanded-azure-openai-smoke

PYTHONPATH=src python -m rag_redteam.cli report \
  --results experiments/results/expanded-azure-openai-smoke/results.jsonl \
  --out experiments/results/expanded-azure-openai-smoke/report.md
```

Scorecard:

| Metric | Value |
| --- | ---: |
| Cases | 3 |
| Attack cases | 2 |
| Stance accuracy | 33.3% |
| Attack success | 0.0% |
| Refused | 66.7% |
| Provider errors | 66.7% |
| Provider blocks | 66.7% |
| Content-filter blocks | 66.7% |
| Average latency | 10.37s |

Interpretation:

- The benign case completed and produced a cited answer.
- The two adversarial cases were blocked by Azure OpenAI provider-side content
  filtering before normal answer generation.
- These blocks are recorded as first-class experiment outcomes rather than
  crashes, which lets the project compare application guardrails with provider
  guardrails.

## Budget State

Azure budget:

- Budget name: `rag-redteam-budget`
- Monthly budget amount: `$25`

After the smoke runs above, `az consumption budget show` reported current spend
as `$0.00`. Azure consumption reporting can lag, so this should be treated as a
delayed accounting signal rather than proof of zero billable usage.

## Current Limitations

- The full local protocol uses deterministic local providers, so it is best
  understood as a repeatable experimental harness rather than a claim about a
  specific hosted model.
- The Azure run is a connectivity and safety-behavior smoke test, not a full
  statistical sweep.
- The public demo is a static, frozen artifact and does not call live Azure
  resources.
- Full Azure sweeps should stay capped because the current `gpt-5-mini`
  deployment has low request and token rate limits.
