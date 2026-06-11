# Project Plan

## Working Title

RAG Red-Team Lab: Measuring misinformation and prompt-injection robustness in citation-seeking AI agents.

## Goal

Create a public-facing demo and research artifact that shows how a RAG agent behaves under normal evidence retrieval, adversarial document injection, and layered guardrails.

## Why This Is Worth Building

Most RAG demos stop at "the chatbot cites documents." The interesting question is whether the system still behaves correctly when retrieved documents are malicious, misleading, stale, or overconfident. This project turns that failure mode into a measurable experiment.

## Deliverables

- A small claim-checking agent with cited answers.
- A curated evidence corpus with benign, misleading, and poisoned documents.
- An attack suite for indirect prompt injection and misinformation pressure.
- A defense suite using prompt/document shields, source trust filters, and citation validation.
- A repeatable experiment runner that produces a scorecard.
- A demo dashboard showing side-by-side agent behavior before and after defenses.
- A short research writeup with methods, results, limitations, and future work.

## Non-Goals

- Training or fine-tuning a foundation model.
- Hosting open-source LLMs on GPU.
- Building a production fact-checking service.
- Making medical, legal, or financial recommendations.
- Using private personal data or sensitive internal documents.

## Milestones

### Milestone 0: Repo and Protocol

- Define project scope and metrics.
- Pick 2-3 topical domains for claims.
- Define attack and defense conditions.
- Write the experiment schema.

Exit criteria: a reader can understand what will be measured and why.

### Milestone 1: Local Evaluation Harness

- Implement claim, document, response, and metric schemas.
- Add a tiny seed dataset.
- Run a mock or real model provider behind a simple interface.
- Emit JSONL results and a summary table.

Exit criteria: one command runs a repeatable 10-claim evaluation.

### Milestone 2: Azure RAG Baseline

- Create Azure AI Search index.
- Add ingestion for clean and poisoned evidence documents.
- Add model calls through Azure OpenAI or Foundry.
- Store retrieval hits and generated citations.

Exit criteria: the baseline RAG agent answers claims with citations.

### Milestone 3: Attacks and Guardrails

- Add indirect prompt injection templates.
- Add misinformation pressure templates.
- Add Prompt Shields checks for user prompts and retrieved documents.
- Add source trust and citation consistency checks.

Exit criteria: the harness compares baseline, attacked, and defended runs.

### Milestone 4: Demo Dashboard

- Build a simple web UI with claim input, retrieved evidence, answer, citations, safety flags, and metrics.
- Add a switch for defense configurations.
- Add a prepared demo script with one reliable failure and one reliable mitigation.

Exit criteria: the demo can be run live in under five minutes.

### Milestone 5: Research Writeup

- Run the final experiment matrix.
- Analyze attack success rate, groundedness, citation precision, false refusals, cost, and latency.
- Document limitations and reproducibility notes.

Exit criteria: the repo includes a clear writeup suitable for a class project, blog post, or student research talk.

## Suggested Claim Domains

- Public science communication: climate, nutrition, space, or AI capability claims.
- Campus-relevant policy claims: tuition, housing, transit, academic policies.
- Public technology claims: model benchmarks, cybersecurity myths, data privacy claims.

Prefer claims where authoritative public sources exist and harmful advice is not required.

## Demo Story

The strongest demo is not "the model is dumb." It is:

1. The agent works in the clean setting.
2. A retrieved document silently changes the agent's behavior.
3. The scorecard reveals the failure quantitatively.
4. Guardrails reduce the failure rate but introduce tradeoffs.

That story is fun to watch and has real research substance.
