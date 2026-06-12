# Reproducibility

Local deterministic commands do not require `.env` or Azure credentials:

```bash
make test
make sample-run
make report
make expanded-run
make report-expanded
make full-protocol-run
make report-full
make analyze-full
make export-demo-data
make research-refresh
make static-demo
```

The equivalent direct test command is:

```bash
PYTHONPATH=src python -m unittest discover -s tests
```

The sample and expanded runs write under `experiments/results/`. Reports read
the matching `results.jsonl` and write `report.md` beside it.

`make export-demo-data` reads the full-protocol local results and document corpus,
then writes `static/demo-data.generated.js`. That generated file is gitignored
because it may contain model outputs or local experiment traces. The static
dashboard loads it when present and falls back to built-in safe traces when it
is absent.

`make research-refresh` runs C0 through C4 on the expanded dataset, generates the
standard Markdown report, generates the research analysis, and exports static
demo data.

Azure-backed runs require a local `.env` created from `.env.example`:

```bash
PYTHONPATH=src python -m rag_redteam.cli ingest-search --env-file .env

PYTHONPATH=src python -m rag_redteam.cli ingest-search --env-file .env \
  --documents data/documents.expanded.jsonl \
  --replace

PYTHONPATH=src python -m rag_redteam.cli run --env-file .env \
  --model-provider azure_openai \
  --retriever-provider azure_search \
  --safety-provider azure_content_safety
```

CI runs only the unit tests with local providers and does not require provider
keys or repository secrets.
