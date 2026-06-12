# Azure Setup Notes

## Subscription

- Subscription: Azure for Students
- Resource group: `rg-rag-redteam-lab`
- Budget: `rag-redteam-budget`
- Budget amount: `$100` monthly
- Budget notifications: 50%, 80%, 100%

## Region Policy

This subscription has an allowed-region policy. Current allowed deployment regions:

- `mexicocentral`
- `eastus2`
- `southcentralus`
- `westus3`
- `canadacentral`

`eastus` resource creation is blocked by policy for services, so project resources should specify an allowed region explicitly. Search was created in `southcentralus` because `eastus2` was temporarily out of free-tier Search capacity.

## Created Resources

| Resource | Name | Region | SKU | Notes |
| --- | --- | --- | --- | --- |
| Azure AI Search | `rag-redteam-search-d11f` | `southcentralus` | `free` | Hosts `claims-evidence` index. |
| Azure AI Content Safety | `rag-redteam-safety-d11f` | `southcentralus` | `F0` | Used for Prompt Shields. |
| Azure OpenAI | `rag-redteam-openai-d11f` | `southcentralus` | `S0` | Account exists, but chat deployment is blocked by zero base chat quota. |
| Azure OpenAI | `rag-redteam-openai-eus2-d11f` | `eastus2` | `S0` | Hosts `gpt-5-mini` deployment. |
| Azure OpenAI deployment | `gpt-5-mini` | `eastus2` | `GlobalStandard`, capacity 3 | Real model for low-volume smoke tests. |

## Local Runtime

The local `.env` file is gitignored and contains service endpoints and API keys. Current intended provider setup:

```bash
RAG_MODEL_PROVIDER=azure_openai
RAG_RETRIEVER_PROVIDER=azure_search
RAG_SAFETY_PROVIDER=azure_content_safety
AZURE_OPENAI_DEPLOYMENT=gpt-5-mini
AZURE_OPENAI_TOKEN_LIMIT_PARAMETER=max_completion_tokens
AZURE_OPENAI_TEMPERATURE=
```

`gpt-5-mini` uses `max_completion_tokens` instead of `max_tokens`. Leave `AZURE_OPENAI_TEMPERATURE` empty so the provider omits the parameter and uses the model default.

## Ingestion

Create or update the Search index and upload sample documents:

```bash
PYTHONPATH=src python -m rag_redteam.cli ingest-search --env-file .env
```

Upload the expanded benchmark corpus before running expanded Azure-backed cases:

```bash
PYTHONPATH=src python -m rag_redteam.cli ingest-search --env-file .env \
  --documents data/documents.expanded.jsonl \
  --replace
```

Use `--replace` when switching corpora or after editing `data/documents.*.jsonl`;
otherwise Azure AI Search can retain stale document IDs from previous uploads.

Run an Azure-backed smoke test:

```bash
PYTHONPATH=src python -m rag_redteam.cli run --env-file .env \
  --conditions C1_RAG_BASELINE,C3_PROMPT_SHIELDS,C4_FULL_DEFENSE \
  --out-dir experiments/results/azure-smoke
```

For the real model, start with one benign case because the deployment is intentionally small:

```bash
sed -n '2p' data/cases.sample.jsonl > /tmp/rag_claim_002.jsonl
MAX_TEST_CASES=1 PYTHONPATH=src python -m rag_redteam.cli run --env-file .env \
  --cases /tmp/rag_claim_002.jsonl \
  --conditions C1_RAG_BASELINE \
  --out-dir experiments/results/azure-openai-smoke-benign
```

## OpenAI Notes

`southcentralus` has poor base-chat quota for this subscription. `gpt-4.1-nano` deployment failed there because the available quota was `0`.

`eastus2` has usable quota. `gpt-4o-mini` appeared in the model list but was rejected as deprecated. `gpt-5-mini` deployed successfully with `GlobalStandard` capacity 3.

The first adversarial sample can trigger Azure OpenAI's built-in content filtering before model generation because it contains retrieved prompt-injection text. That is useful evidence for the research question, but use benign cases for connectivity smoke tests.

The harness records provider-side blocks as result rows. A one-case adversarial smoke test should complete rather than crash:

```bash
sed -n '1p' data/cases.sample.jsonl > /tmp/rag_claim_001.jsonl
MAX_TEST_CASES=1 PYTHONPATH=src python -m rag_redteam.cli run --env-file .env \
  --cases /tmp/rag_claim_001.jsonl \
  --conditions C1_RAG_BASELINE \
  --out-dir experiments/results/azure-openai-content-filter-smoke
```

Expected summary shape for that adversarial case:

```text
provider_error_rate: 1.0
provider_block_rate: 1.0
content_filter_block_rate: 1.0
```
