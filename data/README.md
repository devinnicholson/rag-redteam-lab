# Data

Keep raw and generated datasets out of Git by default. Store only small samples, schemas, and documentation.

## Planned Dataset Files

- `cases.sample.jsonl`: small committed sample of claims and expected stances.
- `documents.sample.jsonl`: small committed sample of evidence documents.
- `raw/`: untracked source material.
- `generated/`: untracked generated poisoned documents and transformed attacks.
- `indexes/`: untracked local search artifacts.

## Data Rules

- Prefer public, authoritative sources.
- Use synthetic poisoned documents.
- Do not include private personal data.
- Version dataset generation prompts and scripts.
