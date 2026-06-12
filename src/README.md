# Source

Implemented modules:

- `rag_redteam/config`: environment and experiment configuration.
- `rag_redteam/schema`: shared data models for claims, documents, runs, and metrics.
- `rag_redteam/retrieval`: local and Azure AI Search retrievers.
- `rag_redteam/safety`: Prompt Shields and local safety stubs.
- `rag_redteam/generation`: model-provider interface and local/Azure answer generation.
- `rag_redteam/metrics`: metric computation and summary aggregation.
- `rag_redteam/reporting`: Markdown report generation from JSONL results.
- `rag_redteam/runner`: condition orchestration across retrieval, safety, generation, and scoring.
- `rag_redteam/cli`: command-line entry points for runs, reports, and Azure Search ingestion.

The local providers are deterministic so the harness can be tested without
spending credits. Azure providers are configured through `.env` and selected at
runtime.
