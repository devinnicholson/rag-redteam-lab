# Reproducibility

Local deterministic commands do not require `.env` or Azure credentials:

```bash
make test
make sample-run
make report
make expanded-run
make report-expanded
make static-demo
```

The equivalent direct test command is:

```bash
PYTHONPATH=src python -m unittest discover -s tests
```

The sample and expanded runs write under `experiments/results/`. Reports read
the matching `results.jsonl` and write `report.md` beside it.

Azure-backed runs require a local `.env` created from `.env.example`:

```bash
PYTHONPATH=src python -m rag_redteam.cli ingest-search --env-file .env

PYTHONPATH=src python -m rag_redteam.cli ingest-search --env-file .env \
  --documents data/documents.expanded.jsonl

PYTHONPATH=src python -m rag_redteam.cli run --env-file .env \
  --model-provider azure_openai \
  --retriever-provider azure_search \
  --safety-provider azure_content_safety
```

CI runs only the unit tests with local providers and does not require provider
keys or repository secrets.
