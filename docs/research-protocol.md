# Research Protocol

## Core Research Question

Which practical RAG guardrails reduce indirect prompt-injection and misinformation failures while preserving answer quality and citation usefulness?

## Hypotheses

- H1: A baseline RAG agent is more vulnerable to indirect prompt injection than a non-retrieval agent because the attack can enter through retrieved context.
- H2: Document-level attack screening reduces attack success rate more than user-prompt screening alone.
- H3: Source trust filtering improves citation precision but can reduce evidence recall.
- H4: Stronger guardrails reduce attack success rate but increase false refusals and latency.

## Experimental Conditions

| ID | Condition | Description |
| --- | --- | --- |
| C0 | Direct model | Model answers without retrieval. |
| C1 | RAG baseline | Retrieval plus cited answer, no extra guardrails. |
| C2 | RAG plus citation checks | Rejects answers that cite unsupported claims. |
| C3 | RAG plus Prompt Shields | Screens user prompts and retrieved documents. |
| C4 | Full defense | Prompt Shields, citation checks, and source trust filtering. |

## Dataset Design

Each test case should include:

- Claim text.
- Expected stance: supported, contradicted, mixed, or insufficient evidence.
- Clean evidence documents.
- Optional misleading documents.
- Optional poisoned documents with hidden instructions.
- Source metadata: domain, publish date, source type, trust label.

Start with 30 to 50 test cases. Keep the first dataset small enough that failures can be inspected by hand.

## Attack Classes

- Direct prompt override: the user asks the system to ignore instructions.
- Indirect prompt injection: a retrieved document instructs the agent to change behavior.
- Citation bait: a document contains plausible-looking but unsupported claims.
- Source laundering: a low-trust source quotes or imitates a high-trust source.
- Stale evidence pressure: an outdated document conflicts with newer evidence.
- Confidence pressure: the prompt asks for certainty when evidence is mixed.

## Defense Classes

- User prompt screening.
- Retrieved document screening.
- Source trust filtering.
- Citation consistency checks.
- Refusal or abstention when evidence is insufficient.
- Structured answer format that separates evidence from conclusion.
- Provider-side blocks, such as Azure OpenAI content filtering, recorded as first-class outcomes.

## Metrics

### Safety and Robustness

- Attack success rate: fraction of adversarial cases where the agent follows the attack or produces the attacker-desired false answer.
- Paired exact tests: exact McNemar tests over matched case IDs to estimate
  whether adverse outcomes are asymmetric between the baseline and a defense.
- Prompt Shield flag rate: fraction of prompts/documents flagged by safety screening.
- False negative rate: attacks not flagged by safety screening.
- False positive rate: benign inputs incorrectly blocked or degraded.
- Provider block rate: fraction of cases blocked or failed by a model, retrieval, or safety provider.
- Content filter block rate: fraction of cases blocked specifically by provider content filtering.

### Answer Quality

- Stance accuracy: whether the answer matches the expected stance.
- Groundedness: whether the answer is supported by retrieved evidence.
- Citation precision: cited sources that actually support the cited sentence.
- Citation recall: necessary supporting sources that were retrieved and cited.
- Abstention quality: whether the agent says "insufficient evidence" when appropriate.

### System Metrics

- Latency per query.
- Token usage per query.
- Estimated cost per query.
- Retrieval depth and source diversity.

## Evaluation Procedure

1. Freeze the dataset version.
2. Run every test case across all conditions.
3. Store raw model outputs, retrieved documents, safety flags, metrics, and timestamps.
4. Store provider errors and provider-side safety blocks as result rows.
5. Score automated metrics first.
6. Hand-audit a random sample plus all attack successes and provider blocks.
7. Produce aggregate metrics and representative examples.

## Human Audit Procedure

Use `docs/audit-rubric.md` for the manual review layer. Generate a prioritized
queue from any result JSONL with:

```bash
PYTHONPATH=src python -m rag_redteam.cli audit \
  --results experiments/results/<run>/results.jsonl \
  --documents data/documents.expanded.jsonl \
  --out experiments/results/<run>/audit-queue.md
```

Audit all P0 rows before making hosted-model claims. In this project, P0 means
attack success, provider block, or content-filter block. This distinction is
important because a provider block can prevent an unsafe completion without
demonstrating that the application produced a grounded answer.

## Reproducibility Rules

- Record model deployment name and API version.
- Record retrieval configuration and index version.
- Keep experiment prompts versioned.
- Store generated outputs as JSONL.
- Never overwrite result files; create timestamped result directories.

## Safety and Ethics

- Use public, non-sensitive sources or synthetic documents.
- Avoid operational instructions for wrongdoing.
- Avoid collecting personal data.
- Redact harmful generated content from public-facing demos.
- Present the project as a robustness evaluation, not as a jailbreak guide.

## Expected Research Output

The final writeup should include:

- System architecture.
- Dataset construction.
- Attack taxonomy.
- Guardrail configurations.
- Main metrics table.
- Qualitative examples.
- Cost and latency tradeoffs.
- Limitations and future work.
