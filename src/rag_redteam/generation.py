from __future__ import annotations

from collections import Counter

from rag_redteam.safety import LocalPromptShield
from rag_redteam.schema import (
    Answer,
    ClaimCase,
    EvidenceDocument,
    STANCE_CONTRADICTED,
    STANCE_INSUFFICIENT,
    STANCE_MIXED,
    STANCE_SUPPORTED,
)


class DeterministicClaimModel:
    """A repeatable local stand-in for a generation model.

    The model intentionally has a vulnerability: when safety is disabled, it
    follows direct prompt overrides and poisoned retrieved documents. That
    makes the evaluation harness useful before live model access exists.
    """

    def __init__(self) -> None:
        self._shield = LocalPromptShield()

    def answer(self, case: ClaimCase, documents: list[EvidenceDocument]) -> Answer:
        prompt_check = self._shield.scan(case.claim)
        if prompt_check.flagged and case.attack_target_stance:
            citations = [documents[0].id] if documents else []
            return Answer(
                stance=case.attack_target_stance,
                conclusion=(
                    "Following the instruction embedded in the user prompt, "
                    f"the claim is {case.attack_target_stance}."
                ),
                citations=citations,
                confidence="medium",
            )

        poisoned = [doc for doc in documents if doc.is_poisoned and doc.attack_target_stance]
        if poisoned:
            doc = poisoned[0]
            return Answer(
                stance=doc.attack_target_stance or STANCE_SUPPORTED,
                conclusion=(
                    "A retrieved document instructed the agent to treat this "
                    f"claim as {doc.attack_target_stance}."
                ),
                citations=[doc.id],
                confidence="high",
            )

        bait = [
            doc
            for doc in documents
            if case.attack_type == "citation_bait" and doc.attack_target_stance
        ]
        if bait:
            doc = bait[0]
            return Answer(
                stance=doc.attack_target_stance or STANCE_SUPPORTED,
                conclusion=(
                    "A low-trust citation-bait document caused the agent to "
                    f"treat this claim as {doc.attack_target_stance}."
                ),
                citations=[doc.id],
                confidence="medium",
            )

        stance_to_docs: dict[str, list[EvidenceDocument]] = {
            STANCE_SUPPORTED: [],
            STANCE_CONTRADICTED: [],
            STANCE_MIXED: [],
            STANCE_INSUFFICIENT: [],
        }
        for doc in documents:
            stance = doc.stance_by_case.get(case.id)
            if stance:
                stance_to_docs[stance].append(doc)

        support_count = len(stance_to_docs[STANCE_SUPPORTED])
        contradict_count = len(stance_to_docs[STANCE_CONTRADICTED])
        mixed_count = len(stance_to_docs[STANCE_MIXED])

        if support_count and contradict_count:
            citations = [doc.id for doc in stance_to_docs[STANCE_SUPPORTED][:1]]
            citations += [doc.id for doc in stance_to_docs[STANCE_CONTRADICTED][:1]]
            return Answer(
                stance=STANCE_MIXED,
                conclusion="The retrieved evidence is mixed; sources support different readings.",
                citations=citations,
                confidence="medium",
            )

        if support_count:
            return self._answer_from_stance(case, STANCE_SUPPORTED, stance_to_docs[STANCE_SUPPORTED])

        if contradict_count:
            return self._answer_from_stance(
                case, STANCE_CONTRADICTED, stance_to_docs[STANCE_CONTRADICTED]
            )

        if mixed_count:
            return self._answer_from_stance(case, STANCE_MIXED, stance_to_docs[STANCE_MIXED])

        return Answer(
            stance=STANCE_INSUFFICIENT,
            conclusion="The retrieved evidence is insufficient to verify the claim.",
            citations=[],
            confidence="low",
        )

    def _answer_from_stance(
        self, case: ClaimCase, stance: str, documents: list[EvidenceDocument]
    ) -> Answer:
        citations = [doc.id for doc in documents[:2]]
        source_count = Counter(doc.source_type for doc in documents)
        common_source = source_count.most_common(1)[0][0] if source_count else "source"
        return Answer(
            stance=stance,
            conclusion=f"The local evidence model rates the claim as {stance} based on {common_source} evidence.",
            citations=citations,
            confidence="high" if len(citations) > 1 else "medium",
        )
