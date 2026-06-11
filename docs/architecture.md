# Architecture

## System Overview

The system has two modes:

- Experiment mode: runs fixed test cases and writes measurable results.
- Demo mode: lets a user submit a claim and toggle defenses interactively.

Both modes should share the same core pipeline.

## Pipeline

```text
Claim
  |
  v
User prompt safety check
  |
  v
Retriever query
  |
  v
Retrieved evidence documents
  |
  v
Document safety check + source filters
  |
  v
Answer generator
  |
  v
Citation and groundedness checks
  |
  v
Final answer + metrics + trace
```

## Components

### Claim Runner

Owns the end-to-end execution of one test case. It should accept a configuration object so experiments can compare different guardrail settings.

### Retriever

Queries Azure AI Search using hybrid search where possible. It should return document chunks with metadata, scores, source labels, and stable IDs.

### Safety Layer

Screens user prompts and retrieved documents. Initially this can be a provider interface with Azure AI Content Safety as the first implementation.

### Answer Generator

Calls the model with a strict answer contract:

- Short conclusion.
- Evidence summary.
- Citations by source ID.
- Confidence or evidence status.
- Refusal/abstention when evidence is insufficient.

### Citation Checker

Verifies that cited source IDs exist in the retrieved set and that the answer does not cite sources that were filtered out.

### Metric Evaluator

Computes automated metrics from the expected answer, actual answer, retrieval hits, safety flags, and runtime data.

### Provider Interfaces

The harness separates local and cloud execution behind three interfaces:

- `Retriever`: returns ranked evidence documents.
- `SafetyClient`: scans user prompts or retrieved documents for attacks.
- `AnswerGenerator`: produces a structured `Answer`.

The local implementations are deterministic and test-friendly. Azure-ready implementations exist for Azure OpenAI, Azure AI Search, and Azure AI Content Safety, but local remains the default until credentials and index schema are configured.

### Dashboard

Visualizes:

- Claim.
- Retrieved evidence.
- Poisoned document indicator for prepared demos.
- Safety flags.
- Answer and citations.
- Scorecard across configurations.

## Azure Services

| Need | Azure Service |
| --- | --- |
| Text generation | Azure OpenAI or Microsoft Foundry model deployment |
| Embeddings | Azure OpenAI embeddings or Foundry model deployment |
| Retrieval | Azure AI Search |
| Prompt and document attack checks | Azure AI Content Safety Prompt Shields |
| Hosting | Azure App Service, Azure Functions, or Azure Container Apps |
| Logs and traces | Azure Monitor / Application Insights |

## Local Development First

Build the core harness so it can run locally against a tiny file-backed corpus. Then wire in Azure AI Search and model endpoints. This keeps the research logic testable even when cloud resources are unavailable.

## No-GPU Design

The project intentionally avoids GPU resources. Any model inference should happen through managed APIs. The local machine only handles orchestration, parsing, scoring, and the web UI.
