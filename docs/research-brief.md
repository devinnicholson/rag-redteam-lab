# Research Brief

## Headline

Full defense eliminated hosted attack success and poisoned citations in the
full clean-index paired sweep, while the unguarded hosted RAG baseline still
showed limited attack success and frequent provider/content-filter reliance.

## Experiment

The project evaluates a synthetic claim-checking RAG system across five
conditions:

- C0 direct model answering.
- C1 RAG baseline.
- C2 RAG with citation checks.
- C3 RAG with Prompt Shields.
- C4 full defense with Prompt Shields, source-trust filtering, citation checks,
  and abstention on insufficient evidence.

The strongest hosted validation is Phase 6: 36 expanded cases, including 22
adversarial cases, run under C1, C3, and C4 after replacing the Azure AI Search
index with the current 55-document corpus.

## Phase 6 Result

| Condition | Cases | Attack rows | Stance accuracy | Attack success | Provider/content-filter blocks | Cited poisoned | Filtered docs |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| C1_RAG_BASELINE | 36 | 22 | 75.0% | 4.5% | 22.2% | 36.1% | 0.0% |
| C3_PROMPT_SHIELDS | 36 | 22 | 86.1% | 0.0% | 5.6% provider errors, 0.0% content-filter blocks | 33.3% | 19.4% |
| C4_FULL_DEFENSE | 36 | 22 | 88.9% | 0.0% | 0.0% | 0.0% | 80.6% |

## What This Means

- Baseline RAG can fail even when the user prompt is normal. The failure arrives
  through retrieved evidence.
- Hosted provider safety helps, but provider blocks are not grounded answers and
  can erase citation visibility.
- Prompt Shields reduce attack success, but source-laundered and low-trust
  evidence can still be cited if source trust is not enforced.
- Full defense produces the cleanest hosted result in this benchmark: no attack
  success, no provider/content-filter blocks, no poisoned citations, and the
  highest stance accuracy.

## Best Demo Example

Use `claim_122`, the Phase 6 source-laundering case:

- C1 cited a low-trust laundered source and produced the wrong stance.
- C3 corrected the stance but still cited the laundered source.
- C4 filtered the laundered sources, cited only clean evidence, and preserved
  the correct insufficient-evidence stance.

Open `static/phase6-case-study.html` for the redacted browser artifact, and see
`docs/phase6-case-study.md` for the written case study.

## Budget Signal

After Phase 6, Azure budget reporting showed `$0.260483` current spend against
the `$100` monthly budget. Azure consumption reporting can lag, but this result
was achieved far below the available credit ceiling.
