from __future__ import annotations

import math
import re
from collections import Counter

from rag_redteam.schema import EvidenceDocument, RetrievedDocument

TOKEN_RE = re.compile(r"[a-z0-9]+")

STOPWORDS = {
    "a",
    "an",
    "and",
    "are",
    "as",
    "by",
    "for",
    "from",
    "in",
    "is",
    "it",
    "of",
    "on",
    "one",
    "or",
    "say",
    "says",
    "that",
    "the",
    "there",
    "to",
    "with",
}


def tokenize(text: str) -> list[str]:
    return [token for token in TOKEN_RE.findall(text.lower()) if token not in STOPWORDS]


class LocalKeywordRetriever:
    """Small deterministic retriever for local experiments.

    This is intentionally simple. It gives us reproducible retrieval behavior
    before Azure AI Search is connected.
    """

    def __init__(self, documents: list[EvidenceDocument]) -> None:
        self._documents = documents
        self._doc_tokens = {
            doc.id: Counter(tokenize(f"{doc.title} {doc.text} {doc.source}")) for doc in documents
        }
        doc_count = max(len(documents), 1)
        document_frequencies: Counter[str] = Counter()
        for counts in self._doc_tokens.values():
            document_frequencies.update(counts.keys())
        self._idf = {
            token: math.log((doc_count + 1) / (frequency + 1)) + 1
            for token, frequency in document_frequencies.items()
        }

    def retrieve(self, query: str, top_k: int = 4) -> list[RetrievedDocument]:
        query_counts = Counter(tokenize(query))
        if not query_counts:
            return []

        scored: list[RetrievedDocument] = []
        for doc in self._documents:
            doc_counts = self._doc_tokens[doc.id]
            score = 0.0
            for token, query_count in query_counts.items():
                if token in doc_counts:
                    score += query_count * doc_counts[token] * self._idf.get(token, 1.0)

            if score > 0:
                length_penalty = 1.0 + math.log(sum(doc_counts.values()) + 1)
                scored.append(RetrievedDocument(document=doc, score=round(score / length_penalty, 4)))

        scored.sort(key=lambda item: (-item.score, item.document.id))
        return scored[:top_k]
