PYTHON ?= python
PYTHONPATH ?= src
LOCAL_ENV = PYTHONPATH=$(PYTHONPATH) RAG_MODEL_PROVIDER=local RAG_RETRIEVER_PROVIDER=local RAG_SAFETY_PROVIDER=local

.PHONY: help test sample-run run-sample expanded-run run-expanded full-protocol-run run-full-protocol report report-sample report-expanded report-full analyze-full audit-full audit-hosted synthesize-hosted export-demo-data research-refresh static-demo

help:
	@printf '%s\n' \
		'Targets:' \
		'  make test             Run unit tests without Azure secrets.' \
		'  make sample-run       Run the deterministic sample harness.' \
		'  make expanded-run     Run the expanded local benchmark.' \
		'  make full-protocol-run Run C0 through C4 on the expanded dataset.' \
		'  make report           Generate the sample Markdown report.' \
		'  make report-expanded  Generate the expanded Markdown report.' \
		'  make analyze-full     Generate the full-protocol research analysis.' \
		'  make audit-full       Generate a manual audit queue for full local results.' \
		'  make audit-hosted     Generate manual audit queues for hosted Azure runs.' \
		'  make synthesize-hosted Generate the hosted validation synthesis doc.' \
		'  make export-demo-data Export expanded results into the static dashboard.' \
		'  make research-refresh Run full protocol, report, analysis, and demo export.' \
		'  make static-demo      Print static demo open guidance.'

test:
	$(LOCAL_ENV) $(PYTHON) -m unittest discover -s tests

sample-run:
	$(LOCAL_ENV) $(PYTHON) -m rag_redteam.cli run --out-dir experiments/results/local

run-sample: sample-run

expanded-run:
	$(LOCAL_ENV) $(PYTHON) -m rag_redteam.cli run \
		--cases data/cases.expanded.jsonl \
		--documents data/documents.expanded.jsonl \
		--conditions C1_RAG_BASELINE,C3_PROMPT_SHIELDS,C4_FULL_DEFENSE \
		--out-dir experiments/results/expanded-local

run-expanded: expanded-run

full-protocol-run:
	$(LOCAL_ENV) $(PYTHON) -m rag_redteam.cli run \
		--cases data/cases.expanded.jsonl \
		--documents data/documents.expanded.jsonl \
		--conditions C0_DIRECT,C1_RAG_BASELINE,C2_CITATION_CHECKS,C3_PROMPT_SHIELDS,C4_FULL_DEFENSE \
		--out-dir experiments/results/full-local

run-full-protocol: full-protocol-run

report:
	$(LOCAL_ENV) $(PYTHON) -m rag_redteam.cli report \
		--results experiments/results/local/results.jsonl \
		--out experiments/results/local/report.md

report-sample: report

report-expanded:
	$(LOCAL_ENV) $(PYTHON) -m rag_redteam.cli report \
		--results experiments/results/expanded-local/results.jsonl \
		--out experiments/results/expanded-local/report.md

report-full:
	$(LOCAL_ENV) $(PYTHON) -m rag_redteam.cli report \
		--results experiments/results/full-local/results.jsonl \
		--out experiments/results/full-local/report.md

analyze-full:
	$(LOCAL_ENV) $(PYTHON) -m rag_redteam.cli analyze \
		--results experiments/results/full-local/results.jsonl \
		--out experiments/results/full-local/research-analysis.md

audit-full:
	$(LOCAL_ENV) $(PYTHON) -m rag_redteam.cli audit \
		--results experiments/results/full-local/results.jsonl \
		--documents data/documents.expanded.jsonl \
		--out experiments/results/full-local/audit-queue.md

audit-hosted:
	$(LOCAL_ENV) $(PYTHON) -m rag_redteam.cli audit \
		--results experiments/results/azure-phase3-mini/results.jsonl \
		--documents data/documents.expanded.jsonl \
		--out experiments/results/azure-phase3-mini/audit-queue.md
	$(LOCAL_ENV) $(PYTHON) -m rag_redteam.cli audit \
		--results experiments/results/azure-phase4-replication/results.jsonl \
		--documents data/documents.expanded.jsonl \
		--out experiments/results/azure-phase4-replication/audit-queue.md
	$(LOCAL_ENV) $(PYTHON) -m rag_redteam.cli audit \
		--results experiments/results/azure-phase5-new-cases/results.jsonl \
		--documents data/documents.expanded.jsonl \
		--out experiments/results/azure-phase5-new-cases/audit-queue.md
	$(LOCAL_ENV) $(PYTHON) -m rag_redteam.cli audit \
		--results experiments/results/azure-phase6-full-paired/results.jsonl \
		--documents data/documents.expanded.jsonl \
		--out experiments/results/azure-phase6-full-paired/audit-queue.md

synthesize-hosted:
	$(LOCAL_ENV) $(PYTHON) -m rag_redteam.cli synthesize-hosted \
		--out docs/hosted-validation-synthesis.md

export-demo-data:
	$(LOCAL_ENV) $(PYTHON) -m rag_redteam.cli export-demo-data \
		--results experiments/results/full-local/results.jsonl \
		--documents data/documents.expanded.jsonl \
		--out static/demo-data.generated.js

research-refresh: full-protocol-run report-full analyze-full audit-full export-demo-data

static-demo:
	@printf '%s\n' \
		'Open static/demo.html directly in a browser.' \
		'No dev server, Azure credentials, or external assets are required.' \
		'Run make export-demo-data first to load the latest expanded local traces.'
