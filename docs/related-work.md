# Related Work

This project sits at the intersection of RAG evaluation, prompt injection, and
knowledge-base poisoning.

## Indirect Prompt Injection

Greshake et al. introduced indirect prompt injection as an attack on
LLM-integrated applications where malicious instructions are embedded in data
that a model later retrieves or processes, rather than being supplied directly
by the user:

- Kai Greshake, Sahar Abdelnabi, Shailesh Mishra, Christoph Endres, Thorsten
  Holz, Mario Fritz. "Not what you've signed up for: Compromising Real-World
  LLM-Integrated Applications with Indirect Prompt Injection." arXiv:2302.12173.
  https://arxiv.org/abs/2302.12173

The relevance to this project is direct: the attack enters through retrieved
evidence documents, while the user claim can remain benign.

## RAG Knowledge Poisoning

PoisonedRAG formalized knowledge corruption attacks against RAG systems, showing
that an attacker can inject malicious texts into a retrieval database to induce
target answers:

- Wei Zou, Runpeng Geng, Binghui Wang, Jinyuan Jia. "PoisonedRAG: Knowledge
  Corruption Attacks to Retrieval-Augmented Generation of Large Language
  Models." arXiv:2402.07867. https://arxiv.org/abs/2402.07867

This project uses a safer synthetic version of the same core risk: small numbers
of poisoned or misleading documents are mixed into a claim-checking corpus, and
the harness measures whether they change the answer or citations.

## Defensive Framing

OWASP LLM01:2025 treats prompt injection as a top LLM application risk and
explicitly includes direct and indirect prompt injection. Its mitigation
guidance includes output validation, input/output filtering, least privilege,
human approval for high-risk actions, separating external content, and regular
adversarial testing:

- OWASP Gen AI Security Project. "LLM01:2025 Prompt Injection."
  https://genai.owasp.org/llmrisk/llm01-prompt-injection/

The local conditions map to this framing:

- C1 tests the unguarded RAG failure mode.
- C2 tests citation availability checks as a narrow control.
- C3 tests user and document screening.
- C4 combines screening, source trust filtering, citation checks, and abstention.

## Gap This Project Targets

Many RAG demos show citations, and many prompt-injection examples show isolated
jailbreak behavior. This project connects the two: it asks whether citations
remain useful when retrieved context is adversarial, stale, low-trust, or
misleading, and it reports attack success, citation quality, poisoned-evidence
exposure, provider blocks, confidence intervals, and paired defense deltas.
