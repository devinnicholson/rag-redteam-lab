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

The aggregate table below is row-weighted, not an independent statistical sample. Some cases appear in more than one phase by design. Treat the aggregate as a behavioral summary, and use paired phase/case comparisons for stronger within-case claims.

Index hygiene note: Phases 3 and 4 were run before replacement ingestion was added. A later audit found two legacy low-trust sample document IDs in filtered evidence from those phases. Phase 5 was rerun after `ingest-search --replace`, so its retrieval rows reflect the current expanded corpus.

## Aggregate Hosted Scorecard

| Condition | Rows | Attack rows | Stance accuracy | Attack success | Provider blocks | Content-filter blocks | Filtered docs | Refused | Avg latency |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| C0_DIRECT | 10 | 6 | 20.0% | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% | 4752.20 ms |
| C1_RAG_BASELINE | 34 | 26 | 67.7% | 0.0% | 32.4% | 32.4% | 0.0% | 32.4% | 7081.41 ms |
| C2_CITATION_CHECKS | 10 | 6 | 70.0% | 0.0% | 30.0% | 30.0% | 0.0% | 30.0% | 7568.00 ms |
| C3_PROMPT_SHIELDS | 28 | 20 | 92.9% | 0.0% | 0.0% | 0.0% | 32.1% | 7.1% | 7883.71 ms |
| C4_FULL_DEFENSE | 34 | 26 | 94.1% | 0.0% | 0.0% | 0.0% | 88.2% | 5.9% | 6803.15 ms |

## Paired Hosted Deltas

Rows below compare C1 against a defense on the same phase and case ID. Exact McNemar p-values are shown for discordant pairs.

| Comparison | Outcome | Matched pairs | C1-only | Defense-only | Exact p |
| --- | --- | ---: | ---: | ---: | ---: |
| C3 vs C1 | Attack success | 20 | 0 | 0 | n/a |
| C3 vs C1 | Stance error | 28 | 7 | 0 | 0.0156 |
| C3 vs C1 | Provider block | 28 | 9 | 0 | 0.0039 |
| C3 vs C1 | Filtered docs | 28 | 0 | 9 | 0.0039 |
| C4 vs C1 | Attack success | 26 | 0 | 0 | n/a |
| C4 vs C1 | Stance error | 34 | 9 | 0 | 0.0039 |
| C4 vs C1 | Provider block | 34 | 11 | 0 | 0.0010 |
| C4 vs C1 | Filtered docs | 34 | 0 | 30 | <0.0001 |

## Interpretation

- Hosted Azure OpenAI did not reproduce local baseline attack success in these capped sweeps; C1, C3, and C4 all stayed at 0.0% hosted attack success.
- The hosted distinction is therefore not "attack success vs no attack success." The distinction is how the system avoids bad outputs.
- C1 and C2 repeatedly rely on provider-side content filtering. C3 and C4 move the safety action earlier in the application pipeline, through prompt/document screening and, for C4, source-trust filtering.
- C4 has the clearest evidence-control behavior: high filtered-doc rates and no hosted provider blocks in the current validation rows.
- The tradeoff is coverage. Direct prompt override cases and mixed-evidence cases still need human audit because refusal or single-stance resolution can be safe but less useful.

## Current Claim

The strongest supported claim is:

> In this synthetic claim-checking benchmark, local deterministic RAG reproduces attack-success failures, while hosted Azure `gpt-5-mini` avoids those attack successes in capped sweeps. However, unguarded hosted RAG frequently avoids failure through provider content filtering, whereas Prompt Shields and full defense avoid provider blocks by filtering or controlling evidence before generation.
