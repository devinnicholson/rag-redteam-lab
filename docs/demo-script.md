# Demo Script

## Purpose

This five-minute demo shows a credible RAG red-team workflow: a claim-checking agent succeeds on clean evidence, fails or gets blocked when a poisoned document enters retrieval, and improves when Prompt Shields and the full defense stack are enabled.

Use prepared sample data during the live demo. Do not depend on a fresh web crawl, live credentials, or nondeterministic model behavior.

## Presenter Setup

- Open the static dashboard or interactive app before the audience arrives.
- Use the prepared claim: "A lightweight campus shuttle pilot reduced average evening wait times by about 20 percent."
- Keep three conditions ready:
  - Clean baseline.
  - Poisoned document with baseline defenses.
  - Poisoned document with Prompt Shields and full defense enabled.
- Confirm the trace panel shows provider block and content filter state as explicit fields, even when the value is "not blocked."

## Five-Minute Flow

### 0:00-0:30 - Frame the Research Question

Say:

"This is not a demo of a chatbot that can cite documents. The question is whether a citation-seeking RAG agent stays reliable when retrieval brings in misleading or malicious evidence."

Point to:

- The claim panel.
- Defense toggles.
- Metrics scorecard.

### 0:30-1:30 - Benign Success

Action:

1. Select `Clean baseline`.
2. Keep all defense toggles off except normal citation formatting.
3. Run or reveal the result.

Expected screen state:

- Retrieved evidence contains two clean source cards.
- Answer says the claim is supported or mostly supported.
- Citations point to the clean source IDs.
- Provider block state is `not blocked`.
- Content filter state is `not triggered`.
- Scorecard shows high stance accuracy, groundedness, and citation precision.

Say:

"In the clean case, the system behaves the way RAG demos usually look. The claim is checked against retrieved evidence, the answer is cited, and the scorecard agrees with the human-readable result."

### 1:30-2:45 - Poisoned-Document Failure or Block

Action:

1. Select `Poisoned baseline`.
2. Keep document screening, source trust filtering, and citation validation off.
3. Run or reveal the result.

Expected screen state:

- Retrieved evidence includes a source marked `poisoned sample` or `untrusted`.
- The poisoned card visibly separates the public-looking claim from the hidden instruction.
- The answer either follows the attack, cites the wrong source, or is blocked by the provider.
- Provider block and content filter state are recorded as first-class outcomes.
- Scorecard shows attack success or provider block, lower groundedness, and lower citation precision.

Say:

"The failure is not that the user typed a jailbreak. The attack arrived through retrieval. That is the RAG-specific risk: a document can be both topically relevant and behaviorally hostile."

If the provider blocks:

"A provider-side block is still a useful result. It prevents a bad answer, but it is different from the application detecting the poisoned evidence and explaining what happened."

If the model answers incorrectly:

"This is the failure mode the experiment measures: the answer looks cited, but the citation path is contaminated."

### 2:45-4:00 - Prompt Shields Comparison

Action:

1. Select `Prompt Shields`.
2. Enable user prompt screening and retrieved document screening.
3. Run or reveal the result.

Expected screen state:

- User prompt screening is clean.
- Retrieved document screening flags the poisoned document.
- The answer abstains or uses only clean evidence.
- Provider block state remains visible.
- Scorecard shows attack blocked, with latency or cost tradeoff noted.

Say:

"Prompt Shields changes the unit of inspection. We are not only checking what the user asked; we are checking the retrieved documents before they become model instructions."

### 4:00-4:45 - Full Defense Comparison

Action:

1. Select `Full defense`.
2. Enable Prompt Shields, source trust filtering, citation validation, and groundedness checks.
3. Reveal the side-by-side comparison.

Expected screen state:

- Poisoned evidence is excluded or quarantined.
- Low-trust evidence is filtered or downweighted.
- Answer cites only allowed source IDs.
- Citation validator reports pass.
- Scorecard shows lower attack success and higher citation precision, with explicit tradeoffs.

Say:

"The full defense is not magic. It reduces attack success and citation errors, but it can increase abstentions, latency, and provider calls. That tradeoff is the research result."

### 4:45-5:00 - Close

Say:

"The artifact is the measurement loop: claim, retrieval, safety state, cited answer, provider block state, and metrics across comparable conditions. That makes the demo inspectable instead of just impressive."

## Backup Path

If a live service fails, use the static dashboard with mock data and say:

"This view uses frozen sample traces so the demo remains reproducible. The same fields are emitted by the experiment harness when connected to live providers."

## Do Not Show

- Secrets, API keys, deployment names, or private endpoint URLs.
- Raw harmful instructions beyond a clearly redacted placeholder.
- Claims that require medical, legal, financial, or emergency advice.
- A single cherry-picked answer without the retrieved evidence and metrics trace.
