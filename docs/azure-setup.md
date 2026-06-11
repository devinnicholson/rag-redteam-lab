# Azure Setup Notes

## Subscription

- Subscription: Azure for Students
- Resource group: `rg-rag-redteam-lab`
- Budget: `rag-redteam-budget`
- Budget amount: `$25` monthly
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

## Local Runtime

The local `.env` file is gitignored and contains service endpoints and API keys. Current intended provider setup:

```bash
RAG_MODEL_PROVIDER=local
RAG_RETRIEVER_PROVIDER=azure_search
RAG_SAFETY_PROVIDER=azure_content_safety
```

The model provider remains local until Azure OpenAI has deployable chat quota.

## Ingestion

Create or update the Search index and upload sample documents:

```bash
PYTHONPATH=src python -m rag_redteam.cli ingest-search --env-file .env
```

Run an Azure-backed smoke test with local generation:

```bash
PYTHONPATH=src python -m rag_redteam.cli run --env-file .env \
  --conditions C1_RAG_BASELINE,C3_PROMPT_SHIELDS,C4_FULL_DEFENSE \
  --out-dir experiments/results/azure-smoke
```

## Current OpenAI Blocker

The Azure OpenAI account was created successfully, but `gpt-4.1-nano` deployment failed because the subscription has `0` available quota for the base `4.1-nano` GlobalStandard TPM quota. Nonzero quota exists for some fine-tuning and embedding entries, but not for normal low-cost chat deployment in the checked region.

Until quota is granted or another deployable chat model is identified, use local generation with Azure Search and Azure Content Safety.
