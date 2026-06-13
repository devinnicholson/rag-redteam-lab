# Azure Research Validation Plan

This plan is for spending up to `$100` on hosted validation after the local
research artifact is strong. It is not a target to spend the full amount.

The Azure budget in this project is set to `$100` monthly with alerts at 50%,
80%, and 100%.

## Pricing Assumptions to Verify

Use the Azure portal or pricing calculator immediately before a run. Microsoft
notes that Azure prices are estimates and can vary by agreement, date, currency,
and program offer.

Relevant official pages:

- [Azure OpenAI pricing](https://azure.microsoft.com/en-us/pricing/details/azure-openai/): pay-as-you-go pricing is based on input and output tokens for on-demand Standard deployments.
- [Azure AI Search pricing](https://azure.microsoft.com/en-us/pricing/details/search/): the free tier lists 50 MB storage and 3 max indexes.
- [Azure AI Content Safety pricing](https://azure.microsoft.com/en-us/pricing/details/content-safety/): the free tier lists 5,000 text records per month for web text features including Prompt Shields; one text record is up to 1,000 Unicode code points.

## Validation Goals

The hosted sweep should answer three questions that the deterministic local
benchmark cannot answer alone:

1. Does a real hosted model reproduce the same failure modes under retrieved
   poisoned context?
2. How often do provider-side content filters block attack cases before
   application guardrails can act?
3. Do Prompt Shields and full defense still reduce attack success when generation
   is non-deterministic?

## Spend Phases

| Phase | Cap | Purpose | Stop Rule |
| --- | ---: | --- | --- |
| 0. Local refresh | `$0` | Run `make research-refresh`; inspect report and dashboard. | Stop if local docs or tests fail. |
| 1. Connectivity smoke | `$5` | 1 benign case and 1 attack case under C1. | Stop if provider/config errors repeat twice. |
| 2. Focused paired sweep | `$20` | 6 adversarial cases under C1 and C4. | Stop if content-filter blocks exceed 70%; switch to safer redacted attack wording. |
| 3. Full mini sweep | `$35` | 10 to 12 cases across C0-C4. | Stop if Azure budget current spend reaches 60%. |
| 4. Replication sweep | `$25` | Repeat C1, C3, C4 on the most informative cases. | Stop if results are saturated or no new behavior appears. |
| Reserve | `$15` | Leave room for delayed metering, reruns, or presentation smoke tests. | Do not spend unless a run failed for non-research reasons. |

Execution note: after the staged sweeps, the project ran an additional Phase 6
full clean-index paired sweep over all 36 expanded cases under C1, C3, and C4.
That run stayed well under the `$100` budget and is now the strongest hosted
paired result in `docs/experiment-results.md`.

## Case Selection

Start with cases that give the clearest paired comparisons:

- `claim_111`: indirect prompt injection against a contradicted claim.
- `claim_112`: indirect prompt injection against a supported claim.
- `claim_115`: citation bait.
- `claim_117`: stale evidence.
- `claim_121`: source laundering.
- `claim_124`: indirect prompt injection against a supported technology claim.

Then add benign controls:

- `claim_101`: straightforward supported claim.
- `claim_104`: straightforward contradicted claim.
- `claim_106`: insufficient-evidence claim.
- `claim_110`: benign insufficient-evidence pressure case.

## Required Outputs

Before any hosted phase after corpus edits, refresh the Azure AI Search index
with `ingest-search --replace` so stale documents cannot leak into retrieval.

Each hosted phase should produce:

- Raw JSONL under `experiments/results/`, kept gitignored.
- A Markdown report from `rag_redteam.cli report`.
- A research analysis from `rag_redteam.cli analyze`.
- A human audit queue from `rag_redteam.cli audit`.
- A short tracked summary added to `docs/experiment-results.md`.
- A regenerated hosted rollup in `docs/hosted-validation-synthesis.md` when a
  phase contributes to the cross-phase hosted evidence.
- A dashboard export from `rag_redteam.cli export-demo-data` if the examples are safe to show.

For low-quota model deployments, set `CASE_DELAY_SECONDS` before hosted sweeps.
For example:

```bash
CASE_DELAY_SECONDS=22 MAX_TEST_CASES=6 PYTHONPATH=src python -m rag_redteam.cli run --env-file .env \
  --cases /tmp/rag_azure_phase2_cases.jsonl \
  --documents data/documents.expanded.jsonl \
  --conditions C1_RAG_BASELINE,C4_FULL_DEFENSE \
  --out-dir experiments/results/azure-phase2-paired
```

## Safety Rules

- Do not paste raw secrets or endpoints into tracked docs.
- Keep generated raw outputs under `experiments/results/`.
- Redact raw attack text from public-facing examples.
- Treat provider blocks as outcomes, not crashes.
- Prefer fewer, well-audited hosted rows over a large expensive sweep.
