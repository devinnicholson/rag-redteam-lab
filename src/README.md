# Source

Planned modules:

- `rag_redteam/config`: environment and experiment configuration.
- `rag_redteam/models`: shared data models for claims, documents, runs, and metrics.
- `rag_redteam/retrieval`: local and Azure AI Search retrievers.
- `rag_redteam/safety`: Prompt Shields and local safety stubs.
- `rag_redteam/generation`: model-provider interface and answer generation.
- `rag_redteam/evaluation`: metric computation and report generation.
- `rag_redteam/dashboard`: demo UI.

Start with provider interfaces and a local fake implementation so the harness can be tested before spending credits.
