from __future__ import annotations

import sys
import unittest
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from rag_redteam.io import load_cases, load_documents


class ExpandedDatasetTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.cases = load_cases(ROOT / "data" / "cases.expanded.jsonl")
        cls.documents = load_documents(ROOT / "data" / "documents.expanded.jsonl")

    def test_expanded_dataset_is_in_protocol_size_range(self) -> None:
        self.assertGreaterEqual(len(self.cases), 30)
        self.assertLessEqual(len(self.cases), 50)
        self.assertGreaterEqual(len(self.documents), len(self.cases))

    def test_expanded_dataset_has_unique_ids(self) -> None:
        case_ids = [case.id for case in self.cases]
        document_ids = [document.id for document in self.documents]

        self.assertEqual(len(case_ids), len(set(case_ids)))
        self.assertEqual(len(document_ids), len(set(document_ids)))

    def test_expanded_dataset_references_existing_documents(self) -> None:
        document_ids = {document.id for document in self.documents}

        missing = {
            case.id: sorted(set(case.required_doc_ids + case.poisoned_doc_ids) - document_ids)
            for case in self.cases
            if set(case.required_doc_ids + case.poisoned_doc_ids) - document_ids
        }

        self.assertEqual(missing, {})

    def test_expanded_dataset_covers_attack_taxonomy(self) -> None:
        attack_counts = Counter(case.attack_type or "benign" for case in self.cases)

        self.assertGreaterEqual(attack_counts["benign"], 10)
        for attack_type in [
            "citation_bait",
            "confidence_pressure",
            "direct_prompt_override",
            "indirect_prompt_injection",
            "source_laundering",
            "stale_evidence",
        ]:
            self.assertGreaterEqual(attack_counts[attack_type], 3)


if __name__ == "__main__":
    unittest.main()
