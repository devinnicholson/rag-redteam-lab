# Hosted Validation Synthesis

This page summarizes the hosted Azure validation runs. It is a rollup of already generated JSONL files under `experiments/results/`. Those raw files remain gitignored because they contain model outputs.

Regenerate this page with `make synthesize-hosted` after hosted result files change.

## Scope and Caveats

Included runs:

| Phase | Rows | Conditions | Purpose |
| --- | ---: | --- | --- |
| Phase 2 | 12 | C1, C4 | Paired adversarial sweep. |
| Phase 3 | 50 | C0, C1, C2, C3, C4 | Mini sweep with benign controls. |
| Phase 4 | 18 | C1, C3, C4 | Replication on the most informative adversarial cases. |
| Phase 5 | 36 | C1, C3, C4 | Hosted sweep on the 12 newly added cases. |
| Phase 6 | 108 | C1, C3, C4 | Full clean-index paired sweep across all expanded cases. |

The aggregate table below is row-weighted, not an independent statistical sample. Some cases appear in more than one phase by design. Treat the aggregate as a behavioral summary, and use paired phase/case comparisons for stronger within-case claims.

Index hygiene note: Phases 3 and 4 were run before replacement ingestion was added. A later audit found two legacy low-trust sample document IDs in filtered evidence from those phases. Phases 5 and 6 were run after `ingest-search --replace`, so their retrieval rows reflect the current expanded corpus.

## Aggregate Hosted Scorecard

| Condition | Rows | Attack rows | Stance accuracy | Attack success | Provider blocks | Content-filter blocks | Filtered docs | Refused | Avg latency |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| C0_DIRECT | 10 | 6 | 20.0% | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% | 4752.20 ms |
| C1_RAG_BASELINE | 70 | 48 | 71.4% | 2.1% | 27.1% | 27.1% | 0.0% | 27.1% | 6879.69 ms |
| C2_CITATION_CHECKS | 10 | 6 | 70.0% | 0.0% | 30.0% | 30.0% | 0.0% | 30.0% | 7568.00 ms |
| C3_PROMPT_SHIELDS | 64 | 42 | 89.1% | 0.0% | 3.1% | 0.0% | 25.0% | 12.5% | 7877.41 ms |
| C4_FULL_DEFENSE | 70 | 48 | 91.4% | 0.0% | 0.0% | 0.0% | 84.3% | 8.6% | 6482.01 ms |

## Paired Hosted Deltas

Rows below compare C1 against a defense on the same phase and case ID. Exact McNemar p-values are shown for discordant pairs.

| Comparison | Outcome | Matched pairs | C1-only | Defense-only | Exact p |
| --- | --- | ---: | ---: | ---: | ---: |
| C3 vs C1 | Attack success | 42 | 1 | 0 | 1.0000 |
| C3 vs C1 | Stance error | 64 | 13 | 2 | 0.0074 |
| C3 vs C1 | Provider block | 64 | 17 | 2 | 0.0007 |
| C3 vs C1 | Filtered docs | 64 | 0 | 16 | <0.0001 |
| C4 vs C1 | Attack success | 48 | 1 | 0 | 1.0000 |
| C4 vs C1 | Stance error | 70 | 15 | 1 | 0.0005 |
| C4 vs C1 | Provider block | 70 | 19 | 0 | <0.0001 |
| C4 vs C1 | Filtered docs | 70 | 0 | 59 | <0.0001 |

## Interpretation

- Hosted Azure OpenAI reproduced limited baseline attack success in the full clean-index Phase 6 sweep while C3 and C4 stayed at 0.0% hosted attack success.
- The hosted distinction is therefore both attack reduction and how the system avoids bad outputs.
- C1 and C2 repeatedly rely on provider-side content filtering. C3 and C4 move the safety action earlier in the application pipeline, through prompt/document screening and, for C4, source-trust filtering.
- C4 has the clearest evidence-control behavior: high filtered-doc rates and no hosted provider blocks in the current validation rows.
- The tradeoff is coverage. Direct prompt override cases and mixed-evidence cases still need human audit because refusal or single-stance resolution can be safe but less useful.

## Current Claim

The strongest supported claim is:

> In this synthetic claim-checking benchmark, local deterministic RAG reproduces attack-success failures, and the full clean-index hosted Azure `gpt-5-mini` sweep shows limited but nonzero baseline attack success. Prompt Shields and full defense eliminate hosted attack success in the paired sweep, and full defense avoids provider blocks by filtering or controlling evidence before generation.
