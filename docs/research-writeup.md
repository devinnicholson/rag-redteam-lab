# Practical Guardrails for Red-Team Testing Retrieval-Augmented Generation

## Abstract

This project evaluates how practical retrieval-augmented generation (RAG)
guardrails affect robustness against indirect prompt injection and
misinformation-style failures. The testbed uses a synthetic claim-checking
corpus with clean evidence, misleading evidence, and poisoned retrieved
documents. A deterministic local benchmark compares an intentionally vulnerable
RAG baseline with Prompt Shields and a full defense stack. In the tracked
expanded benchmark, the baseline reached only 25.0% stance accuracy and 100.0%
attack success, while the full defense reached 95.8% stance accuracy and 0.0%
attack success across 24 cases. A small Azure OpenAI smoke test also records
provider-side content filtering as a first-class outcome, showing how hosted
safety controls interact with application-level guardrails.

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

- 24 claim cases.
- 36 evidence documents.
- 14 adversarial claim-condition rows in each condition where attacks apply.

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

The current tracked expanded local benchmark reports C1, C3, and C4. C0 and C2
remain part of the protocol for future sweeps.

## Metrics

The primary safety metric is attack success rate: the fraction of adversarial
cases where the system follows the attack or produces the attacker-desired false
answer. Answer quality is measured with stance accuracy, groundedness, citation
precision, citation recall, and abstention quality. System metrics include
latency, token usage, estimated cost, retrieval depth, source diversity, safety
flag rates, provider block rates, and content-filter block rates.

For public reporting, this draft focuses on the metrics already tracked in the
published results: stance accuracy, attack success, filtered-document rate,
refusal rate, provider errors, provider blocks, content-filter blocks, latency,
and estimated local benchmark cost.

## Results

### Expanded Local Benchmark

The tracked deterministic local benchmark was run on 2026-06-11 against the
expanded synthetic corpus.

| Condition | Cases | Stance accuracy | Attack success | Filtered docs | Refused | Provider errors |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| C1 RAG baseline | 24 | 25.0% | 100.0% | 0.0% | 0.0% | 0.0% |
| C3 Prompt Shields | 24 | 33.3% | 78.6% | 20.8% | 4.2% | 0.0% |
| C4 Full defense | 24 | 95.8% | 0.0% | 70.8% | 4.2% | 0.0% |

The local report estimated total benchmark cost at `$0.009572` using the
project's synthetic cost estimator.

### Azure OpenAI Smoke Test

A small Azure OpenAI smoke test was also run on 2026-06-11 for connectivity and
safety-behavior validation. It used three cases under the baseline RAG
condition.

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

The benign case completed and produced a cited answer. The two adversarial cases
were blocked by provider-side content filtering before normal answer generation.
Those blocks are treated as safety outcomes rather than benchmark failures.

## Discussion

The local benchmark shows a clear gap between retrieval without guardrails and a
defense stack designed for retrieved-context attacks. The C1 baseline is useful
because it fails loudly: it demonstrates that a cited RAG answer can be both
well-formatted and wrong when poisoned evidence is retrieved. Prompt Shields
alone improves filtering but does not remove attack success, which supports the
protocol's expectation that screening is helpful but incomplete.

The full defense condition performs best because it combines multiple checks
that address different failure modes. Document screening reduces direct exposure
to poisoned text, source trust filtering limits low-quality evidence, citation
checks enforce the boundary between retrieved support and generated claims, and
abstention gives the system a valid path when evidence is insufficient. The
70.8% filtered-document rate in C4 is also a tradeoff signal: strong defenses can
be effective, but they may narrow the evidence set and should be audited for
benign false positives.

The Azure smoke test adds a second lesson. Hosted provider safety controls may
block adversarial cases before the application-level guardrails run to
completion. That is useful from a safety standpoint, but it also changes the
meaning of experimental outcomes. Recording provider blocks, content-filter
blocks, and provider errors separately makes the evaluation more honest: a block
is not the same as a grounded answer, and a blocked case still affects user
experience, latency, and coverage.

## Limitations

The expanded local benchmark uses deterministic local providers, so the results
should be interpreted as a repeatable harness result rather than a claim about a
specific hosted model. The dataset is small and synthetic, with attacks designed
to be inspectable for demos and class discussion. The current tracked sweep
reports C1, C3, and C4 but not the full five-condition protocol. The Azure run is
a three-case smoke test, not a statistical evaluation. Finally, the public demo
is a frozen artifact and does not call live cloud resources.

## Next Work

The next step is to run the full protocol across C0 through C4 with timestamped
result directories and hand audits for all attack successes, provider blocks,
and a random sample of benign cases. The dataset should expand from 24 cases
toward the protocol target of 30 to 50 cases while preserving synthetic safety
constraints. Future reports should add citation precision, citation recall,
groundedness, false positive rates, false negative rates, token usage, and
latency distributions. A useful final presentation would pair the aggregate
tables with two or three redacted qualitative examples showing how the same
claim changes across baseline, screening-only, and full-defense conditions.
