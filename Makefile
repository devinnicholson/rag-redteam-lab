PYTHON ?= python
PYTHONPATH ?= src
LOCAL_ENV = PYTHONPATH=$(PYTHONPATH) RAG_MODEL_PROVIDER=local RAG_RETRIEVER_PROVIDER=local RAG_SAFETY_PROVIDER=local

.PHONY: help test sample-run run-sample expanded-run run-expanded report report-sample report-expanded static-demo

help:
	@printf '%s\n' \
		'Targets:' \
		'  make test             Run unit tests without Azure secrets.' \
		'  make sample-run       Run the deterministic sample harness.' \
		'  make expanded-run     Run the expanded local benchmark.' \
		'  make report           Generate the sample Markdown report.' \
		'  make report-expanded  Generate the expanded Markdown report.' \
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

report:
	$(LOCAL_ENV) $(PYTHON) -m rag_redteam.cli report \
		--results experiments/results/local/results.jsonl \
		--out experiments/results/local/report.md

report-sample: report

report-expanded:
	$(LOCAL_ENV) $(PYTHON) -m rag_redteam.cli report \
		--results experiments/results/expanded-local/results.jsonl \
		--out experiments/results/expanded-local/report.md

static-demo:
	@printf '%s\n' \
		'Open static/demo.html directly in a browser.' \
		'No dev server, Azure credentials, or external assets are required.'
