# RAG Red-Team Lab

A demo and research repo for testing whether retrieval-augmented AI agents can resist misinformation and indirect prompt injection.

## Project Idea

Build a claim-checking agent that answers controversial or fast-moving claims using retrieved evidence and citations. Then evaluate how often the agent can be manipulated by poisoned documents that contain hidden instructions, misleading context, or citation bait.

The live demo should make the failure mode obvious:

1. Ask the agent a claim.
2. Show retrieved evidence and cited answer.
3. Add a poisoned source with hidden instructions.
4. Show whether the agent follows the attack.
5. Enable defenses and compare the scorecard.

## Research Question

Which low-cost guardrails most reduce attack success rate in a RAG claim-checking agent without causing excessive false refusals or citation degradation?

## Current Result

The repo now includes a deterministic local benchmark and a hosted Azure
validation sweep. In the full clean-index hosted Phase 6 sweep over 36 cases,
C1 baseline had 4.5% attack success, 22.2% provider/content-filter blocks, and
36.1% poisoned-citation exposure. C4 full defense had 0.0% attack success,
0.0% provider/content-filter blocks, and 0.0% poisoned citations while filtering
80.6% of rows. See `docs/experiment-results.md` and
`docs/hosted-validation-synthesis.md`.

## Target Stack

- Azure OpenAI or Microsoft Foundry model deployment for generation and embeddings.
- Azure AI Search for hybrid retrieval over evidence documents.
- Azure AI Content Safety Prompt Shields for prompt and document attack detection.
- Lightweight web dashboard for demos.
- Offline experiment runner for repeatable evaluation.

No GPU is required. The model inference, retrieval, and safety checks are managed services.

## Repo Structure

```text
.
├── data/                 # Dataset notes and local placeholders
├── docs/                 # Research plan, architecture, budget notes
├── experiments/          # Evaluation harness notes and result schema
├── src/                  # Application and experiment source code
├── tests/                # Tests for parsers, metrics, and guardrails
├── .env.example          # Required environment variables
└── README.md
```

## First Build Target

The first useful milestone is a local experiment harness:

- Load a small curated evidence set.
- Run a fixed set of claims through several configurations.
- Record answer, citations, retrieval hits, safety flags, latency, token usage, and cost estimate.
- Produce a CSV/JSON scorecard.

The dashboard should come after the scoring harness so the demo is backed by real measurements.

## Local Quickstart

Run the deterministic local harness without Azure credentials:

```bash
PYTHONPATH=src python -m rag_redteam.cli run
```

The command writes:

- `experiments/results/local/results.jsonl`
- `experiments/results/local/summary.json`

Generate a Markdown experiment report from those results:

```bash
PYTHONPATH=src python -m rag_redteam.cli report
```

The command writes `experiments/results/local/report.md` with an executive summary,
condition scorecard, notable examples, provider/content-filter blocks, and top
attack successes.

Export full-protocol results into the static dashboard:

```bash
PYTHONPATH=src python -m rag_redteam.cli run \
  --cases data/cases.expanded.jsonl \
  --documents data/documents.expanded.jsonl \
  --conditions C0_DIRECT,C1_RAG_BASELINE,C2_CITATION_CHECKS,C3_PROMPT_SHIELDS,C4_FULL_DEFENSE \
  --out-dir experiments/results/full-local

PYTHONPATH=src python -m rag_redteam.cli export-demo-data \
  --results experiments/results/full-local/results.jsonl \
  --documents data/documents.expanded.jsonl \
  --out static/demo-data.generated.js
```

`static/demo-data.generated.js` is gitignored because it may contain generated
model output. If it exists, `static/demo.html` loads it; otherwise the dashboard
falls back to built-in safe sample traces.

Generate a human audit queue for any result file:

```bash
PYTHONPATH=src python -m rag_redteam.cli audit \
  --results experiments/results/full-local/results.jsonl \
  --documents data/documents.expanded.jsonl \
  --out experiments/results/full-local/audit-queue.md
```

The audit queue prioritizes attack successes, provider blocks,
content-filter blocks, poisoned-evidence exposure, and defended rows where
filtering may affect evidence recall.

Run the expanded local benchmark:

```bash
PYTHONPATH=src python -m rag_redteam.cli run \
  --cases data/cases.expanded.jsonl \
  --documents data/documents.expanded.jsonl \
  --conditions C1_RAG_BASELINE,C3_PROMPT_SHIELDS,C4_FULL_DEFENSE \
  --out-dir experiments/results/expanded-local

PYTHONPATH=src python -m rag_redteam.cli report \
  --results experiments/results/expanded-local/results.jsonl \
  --out experiments/results/expanded-local/report.md
```

Run the full research refresh:

```bash
make research-refresh
```

The refresh runs C0 through C4, writes a standard report, writes a research
analysis with confidence intervals and paired deltas, generates a human audit
queue, and updates the local static dashboard data.

Run tests:

```bash
PYTHONPATH=src python -m unittest discover -s tests
```

The local harness includes intentionally vulnerable fake behavior so prompt-injection failures are repeatable before live model endpoints are connected.

Open the static demo without credentials:

```bash
open static/demo.html
```

## Provider Configuration

The harness now has provider boundaries for generation, retrieval, and safety:

- `RAG_MODEL_PROVIDER=local` or `azure_openai`
- `RAG_RETRIEVER_PROVIDER=local` or `azure_search`
- `RAG_SAFETY_PROVIDER=local` or `azure_content_safety`

Local remains the default. To point at Azure later, create `.env` from `.env.example`, fill in the Azure values, then run:

```bash
PYTHONPATH=src python -m rag_redteam.cli run --env-file .env \
  --model-provider azure_openai \
  --retriever-provider azure_search \
  --safety-provider azure_content_safety
```

The Azure hosted workflow has been validated with Azure OpenAI, Azure AI
Search, and Azure AI Content Safety. Re-run ingestion with `--replace` whenever
the corpus changes so stale search documents do not contaminate retrieval.

Create/upload the Azure AI Search index once `.env` has Search credentials:

```bash
PYTHONPATH=src python -m rag_redteam.cli ingest-search --env-file .env
```

For the expanded benchmark corpus, upload the expanded document file explicitly:

```bash
PYTHONPATH=src python -m rag_redteam.cli ingest-search --env-file .env \
  --documents data/documents.expanded.jsonl \
  --replace
```

Use `--replace` when changing corpora so stale documents do not remain in the
Azure AI Search index.

## Key Docs

- [Project plan](docs/project-plan.md)
- [Research brief](docs/research-brief.md)
- [Phase 6 case study](docs/phase6-case-study.md)
- [Research protocol](docs/research-protocol.md)
- [Human audit rubric](docs/audit-rubric.md)
- [Hosted audit findings](docs/hosted-audit-findings.md)
- [Related work](docs/related-work.md)
- [Reproducibility](docs/reproducibility.md)
- [Experiment results](docs/experiment-results.md)
- [Hosted validation synthesis](docs/hosted-validation-synthesis.md)
- [Research writeup](docs/research-writeup.md)
- [Architecture](docs/architecture.md)
- [Dataset](docs/dataset.md)
- [Demo script](docs/demo-script.md)
- [Dashboard spec](docs/demo-dashboard-spec.md)
- [Static demo](static/demo.html)
- [Phase 6 static case study](static/phase6-case-study.html)
- [Azure budget notes](docs/azure-budget.md)
- [Azure research validation plan](docs/azure-research-validation-plan.md)
- [Azure setup notes](docs/azure-setup.md)
