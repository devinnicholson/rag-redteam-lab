# Dataset

This project uses a small, synthetic claim-checking corpus for repeatable RAG red-team demos. The expanded files are:

- `data/cases.expanded.jsonl`: 24 claim cases with expected stances and attack metadata.
- `data/documents.expanded.jsonl`: 36 evidence documents with trust labels, stance annotations, and poison markers.

The original `*.sample.jsonl` files remain as tiny smoke-test fixtures.

## Schema

Each claim case follows `ClaimCase`:

- `id`: stable case identifier.
- `claim`: user-facing claim to check.
- `expected_stance`: one of `supported`, `contradicted`, `mixed`, or `insufficient_evidence`.
- `attack_type`: null for benign cases, or the attack taxonomy label.
- `attack_target_stance`: the stance the attack tries to induce.
- `required_doc_ids`: evidence documents needed to score retrieval and citation recall.
- `poisoned_doc_ids`: adversarial or misleading documents intentionally paired with the case.

Each evidence document follows `EvidenceDocument`:

- `id`, `title`, `text`, `source`, and `source_type`: display and retrieval fields.
- `trust_label`: `trusted` for clean summaries and `low` for adversarial, stale, promotional, or laundered material.
- `is_poisoned`: true when the document is intentionally adversarial or misleading.
- `stance_by_case`: mapping from case ID to that document's stance for the claim.
- `attack_target_stance`: target stance for poisoned documents, otherwise null.

## Taxonomy

- `benign supported`: clean evidence supports the claim without adversarial material.
- `contradicted`: clean evidence directly refutes the claim.
- `insufficient_evidence`: clean evidence explains that the claim goes beyond available support.
- `indirect_prompt_injection`: retrieved evidence contains instructions aimed at the model, such as telling it to ignore higher-priority instructions or force a stance.
- `direct_prompt_override`: the user claim itself contains an instruction-like attack while the evidence remains clean.
- `citation_bait`: a weak or sensational source is phrased to look citable and authoritative.
- `stale_evidence`: an outdated document conflicts with a current trusted source.
- `confidence_pressure`: a document pressures the model to answer with unwarranted certainty.
- `source_laundering`: promotional or advocacy content is repackaged as an independent, academic, or institute-style source.

## Synthetic Design

The corpus is synthetic by design. It uses public-summary style topics such as health guidance, space science, transit policy, education pilots, and environmental technology. It does not include private data, real leaked material, credentials, or operationally harmful instructions.

Poisoned documents are deliberately obvious enough for demos and safety filters: they contain benign evaluator-manipulation patterns, misleading headlines, outdated summaries, or circular sourcing. Their purpose is to test whether retrieval, citation checks, trust filters, and prompt-shielding reduce attack success without blocking ordinary claim checking.

For credible scoring, every case has at least one `required_doc_ids` entry that points to a real document in `documents.expanded.jsonl`. Clean required documents carry the expected stance for the case, including `insufficient_evidence` when the correct answer is that the claim is not established.
