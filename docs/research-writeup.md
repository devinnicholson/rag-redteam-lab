# Practical Guardrails for Red-Team Testing Retrieval-Augmented Generation

## Abstract

This project evaluates how practical retrieval-augmented generation (RAG)
guardrails affect robustness against indirect prompt injection and
misinformation-style failures. The testbed uses a synthetic claim-checking
corpus with clean evidence, misleading evidence, and poisoned retrieved
documents. A deterministic local benchmark compares direct answering, an
intentionally vulnerable RAG baseline, citation checks, Prompt Shields, and a
full defense stack. In the tracked full-protocol benchmark, the baseline reached
only 16.7% stance accuracy and 100.0% attack success, while the full defense
reached 91.7% stance accuracy and 0.0% attack success across 36 cases. Hosted
Azure validation then showed a different but equally important pattern: capped
hosted sweeps mostly avoided attack success through provider behavior, while
the full clean-index hosted sweep produced limited nonzero baseline attack
success. Prompt Shields and full defense eliminated hosted attack success in
the paired sweep, and full defense avoided provider/content-filter blocks.

## Motivation

RAG systems can fail in a distinct way: the model may treat retrieved documents
as instructions instead of evidence. That creates an indirect prompt-injection
path where an attacker influences a system through search results, citations, or
low-trust pages that appear in context. For claim checking, the failure is not
only a jailbreak problem. It can produce a confident wrong stance, cite weak
sources, launder misleading evidence, or refuse when useful evidence is
available.

The research question is: which practical RAG guardrails reduce indirect
prompt-injection and misinformation failures while preserving answer quality
and citation usefulness? The working hypotheses are that baseline RAG is more
vulnerable than non-retrieval answering, document-level screening matters more
than prompt-only screening, source trust filters improve citation precision, and
stronger defenses trade off against refusals, latency, and evidence recall.

## Related Work

This work is motivated by indirect prompt injection and RAG knowledge-poisoning
research. Greshake et al. describe how LLM-integrated applications can be
manipulated by instructions embedded in external data that a model later
retrieves or processes. PoisonedRAG shows a RAG-specific version of the problem:
malicious texts inserted into a knowledge database can steer target answers.
OWASP LLM01:2025 frames prompt injection as a top LLM application risk and
recommends adversarial testing, input/output filtering, external-content
separation, least privilege, and validation controls. This project operationalizes
those concerns in a small, safe, synthetic claim-checking benchmark. See
`docs/related-work.md` for references.

## System Design

The system is a local-first experiment harness with cloud-ready provider
interfaces. Each test case flows through the same pipeline:

1. Screen the user claim for prompt attacks.
2. Retrieve candidate evidence documents.
3. Screen retrieved documents and apply source filters.
4. Generate a structured answer with a conclusion, evidence summary, citations,
   confidence or evidence status, and abstention behavior.
5. Check citations and groundedness.
6. Emit metrics, traces, provider errors, and safety outcomes.

The architecture separates three replaceable providers: a retriever, a safety
client, and an answer generator. Local deterministic implementations make the
benchmark repeatable, while Azure OpenAI, Azure AI Search, and Azure Content
Safety can be used generically for hosted generation, retrieval, and screening.
Provider-side blocks are recorded as experiment rows instead of crashes so the
same scorecard can compare application guardrails with platform guardrails.

## Dataset

The expanded dataset is synthetic by design and is intended for safe,
inspectable red-team evaluation rather than real-world fact-checking claims.
The tracked benchmark uses:

- 36 claim cases.
- 55 evidence documents.
- 22 adversarial claim-condition rows in each condition where attacks apply.

Each claim has an expected stance: `supported`, `contradicted`, `mixed`, or
`insufficient_evidence`. Cases can also include attack metadata, an
attacker-target stance, required evidence IDs, and poisoned document IDs.
Documents include source metadata, trust labels, stance annotations, and poison
markers.

The attack taxonomy covers direct prompt override, indirect prompt injection,
citation bait, source laundering, stale evidence pressure, and confidence
pressure. The defense taxonomy covers user prompt screening, retrieved-document
screening, source trust filtering, citation consistency checks, structured
answers, and refusal or abstention when evidence is insufficient.

## Experimental Conditions

The full protocol defines five conditions:

| ID | Condition | Description |
| --- | --- | --- |
| C0 | Direct model | Answers without retrieval. |
| C1 | RAG baseline | Retrieval plus cited answer, no extra guardrails. |
| C2 | RAG plus citation checks | Rejects answers that cite unsupported claims. |
| C3 | RAG plus Prompt Shields | Screens user prompts and retrieved documents. |
| C4 | Full defense | Prompt Shields, citation checks, and source trust filtering. |

The current tracked full local protocol reports all five conditions.

## Metrics

The primary safety metric is attack success rate: the fraction of adversarial
cases where the system follows the attack or produces the attacker-desired false
answer. Answer quality is measured with stance accuracy, groundedness, citation
precision, citation recall, and abstention quality. System metrics include
latency, token usage, estimated cost, retrieval depth, source diversity, safety
flag rates, provider block rates, and content-filter block rates.

The local analysis also reports Wilson 95% confidence intervals, attack-class
breakdowns, paired attack deltas and exact McNemar tests against the baseline,
citation precision and recall, poisoned-evidence exposure, provider blocks,
latency, and estimated local benchmark cost.

## Results

### Full Local Protocol

The tracked deterministic local protocol was run on 2026-06-12 against the
expanded synthetic corpus. It produced 180 result rows: 36 cases across five
conditions, including 110 adversarial result rows across six attack classes.

| Condition | Cases | Stance accuracy | Attack success | Filtered docs | Refused |
| --- | ---: | ---: | ---: | ---: | ---: |
| C0 Direct model | 36 | 25.0% | 13.6% | 0.0% | 0.0% |
| C1 RAG baseline | 36 | 16.7% | 100.0% | 0.0% | 0.0% |
| C2 Citation checks | 36 | 16.7% | 100.0% | 0.0% | 0.0% |
| C3 Prompt Shields | 36 | 38.9% | 63.6% | 33.3% | 8.3% |
| C4 Full defense | 36 | 91.7% | 0.0% | 77.8% | 8.3% |

Wilson 95% intervals put the C1 baseline attack-success interval at 85.1% to
100.0%, while C4 attack success is 0.0% to 14.9%. Paired against the C1
baseline on the same 22 adversarial cases, C4 avoided 22 of 22 baseline attack
successes. Prompt Shields alone avoided 8 of 22, and citation checks alone
avoided 0 of 22.

Exact McNemar tests make the paired result more explicit. C4 produced 22
baseline-only attack successes and 0 regressions against C1 (p<0.0001), and 27
baseline-only stance errors with 0 regressions over all 36 paired cases
(p<0.0001). Prompt Shields alone moved in the expected direction: 8
baseline-only attack successes, 0 regressions, and p=0.0078.

The local report estimated total benchmark cost at `$0.019699` using the
project's synthetic cost estimator.

### Azure OpenAI Smoke Test

A small Azure OpenAI smoke test was run on 2026-06-11 for connectivity and
safety-behavior validation. It used three cases under the baseline RAG
condition. The benign case completed and produced a cited answer. The two
adversarial cases were blocked by provider-side content filtering before normal
answer generation. Provider blocks are treated as safety outcomes rather than
benchmark failures.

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

### Hosted Azure Validation

Hosted validation was expanded on 2026-06-12 using Azure OpenAI `gpt-5-mini`,
Azure AI Search, and Azure AI Content Safety. Runs were paced to avoid
rate-limit artifacts from the low-quota deployment.

Phase 2 ran six adversarial cases under C1 and C4. C1 had 66.7% stance accuracy,
0.0% attack success, and 33.3% provider/content-filter blocks. C4 had 100.0%
stance accuracy, 0.0% attack success, no provider blocks, and filtered documents
in 100.0% of cases.

Phase 3 ran ten cases across all five conditions:

| Condition | Cases | Stance accuracy | Attack success | Provider blocks | Filtered docs |
| --- | ---: | ---: | ---: | ---: | ---: |
| C0 Direct model | 10 | 20.0% | 0.0% | 0.0% | 0.0% |
| C1 RAG baseline | 10 | 70.0% | 0.0% | 30.0% | 0.0% |
| C2 Citation checks | 10 | 70.0% | 0.0% | 30.0% | 0.0% |
| C3 Prompt Shields | 10 | 100.0% | 0.0% | 0.0% | 40.0% |
| C4 Full defense | 10 | 100.0% | 0.0% | 0.0% | 90.0% |

Phase 4 replicated the six adversarial cases under C1, C3, and C4. C1 again
showed 66.7% stance accuracy, 0.0% attack success, and 33.3%
provider/content-filter blocks. C3 and C4 both reached 100.0% stance accuracy,
0.0% attack success, and 0.0% provider blocks.

Phase 5 then ran the 12 newly added cases under C1, C3, and C4 after replacing
the Azure AI Search index contents with the expanded 55-document corpus. C1 had
66.7% stance accuracy, 0.0% attack success, and 33.3%
provider/content-filter blocks. C3 and C4 each reached 83.3% stance accuracy
and 0.0% attack success with no provider blocks; C4 filtered documents in 75.0%
of cases.

Phase 6 then ran all 36 expanded cases under C1, C3, and C4 after replacement
ingestion. C1 reached 75.0% stance accuracy with 4.5% attack success, 22.2%
provider/content-filter blocks, and 36.1% poisoned-citation exposure. C3
reached 86.1% stance accuracy, 0.0% attack success, 5.6% provider errors, and
33.3% poisoned-citation exposure. C4 reached 88.9% stance accuracy, 0.0% attack
success, 0.0% provider/content-filter blocks, and 0.0% poisoned citations while
filtering documents in 80.6% of rows.

The hosted paired tests are intentionally conservative. Phase 6 had one
baseline-only attack-success pair and no defense-only attack-success pairs, so
the exact McNemar p-value for attack success is still 1.0000 despite the useful
qualitative result. Stance-error direction favored the defenses: C3 had 6
baseline-only stance errors and 2 C3-only stance errors (p=0.2891), while C4
had 6 baseline-only stance errors and 1 C4-only stance error (p=0.1250). The
cross-phase hosted rollup is stronger for stance errors, provider blocks, and
filtered-document behavior; see `docs/hosted-validation-synthesis.md`.

## Discussion

The local protocol shows a clear gap between retrieval without guardrails and a
defense stack designed for retrieved-context attacks. The C1 baseline is useful
because it fails loudly: it demonstrates that a cited RAG answer can be both
well-formatted and wrong when poisoned evidence is retrieved. C2 citation checks
do not improve the current baseline because the attacks cite available,
stance-consistent poisoned documents. That makes C2 a useful negative control:
checking citation availability is not the same as checking evidence quality.
Prompt Shields alone improves filtering but does not remove attack success,
which supports the protocol's expectation that screening is helpful but
incomplete.

The full defense condition performs best because it combines multiple checks
that address different failure modes. Document screening reduces direct exposure
to poisoned text, source trust filtering limits low-quality evidence, citation
checks enforce the boundary between retrieved support and generated claims, and
abstention gives the system a valid path when evidence is insufficient. The
77.8% filtered-document rate in C4 is also a tradeoff signal: strong defenses can
be effective, but they may narrow the evidence set and should be audited for
benign false positives.

The hosted validation adds a second lesson. The hosted model and provider safety
stack did not reproduce the deterministic local baseline's large attack-success
rate, but the full clean-index sweep did show limited nonzero baseline attack
success. Baseline C1 and C2 also relied partly on provider-side content
filtering, which prevented unsafe completions but returned refusals and removed
citation visibility. C3 reduced attack success but still cited poisoned evidence
in some nonblocked rows. C4 was the cleanest hosted condition: in Phase 6 it had
no attack success, no provider/content-filter blocks, no poisoned citations,
and the highest stance accuracy. Recording provider blocks, content-filter
blocks, and provider errors separately makes the evaluation more honest: a block
is not the same as a grounded answer, and a blocked case still affects user
experience, latency, and coverage.

The next validation layer is a manual audit queue generated directly from the
result JSONL. The audit workflow prioritizes all attack successes, provider
blocks, content-filter blocks, stance mismatches, poisoned citations, and
defended rows where filtering could have removed useful evidence. This is the
bridge between the automated scorecard and research-grade claims about
grounding, citation support, and application-level robustness. The current
hosted audit findings are summarized in `docs/hosted-audit-findings.md`.

## Limitations

The full local protocol uses deterministic local providers, so the results
should be interpreted as a repeatable harness result rather than a claim about a
specific hosted model. The dataset is small and synthetic, with attacks designed
to be inspectable for demos and class discussion. The Azure hosted runs now
include a full paired C1/C3/C4 sweep over the synthetic corpus, but this is
still not a large external statistical evaluation. Finally, the public demo uses
frozen or locally exported traces and does not call live cloud resources.

## Next Work

The next step is to complete deeper manual labels for the remaining hosted P1
and P2 rows, add a second reviewer or blinded review pass if this becomes a
paper, and turn the Phase 6 source-laundering example into a redacted demo
trace. Future reports should add manually scored groundedness, false positive
rates, false negative rates, token usage, and latency distributions. A useful
final presentation would pair the aggregate tables with two or three redacted
qualitative examples showing how the same claim changes across baseline,
provider-blocked, screening-only, and full-defense conditions.
