import os
import sys
import unittest

ROOT = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, ROOT)

from Core.models import AtomicClaim, EvidenceItem, Verdict
from verification.claim_extractor import extract_claims
from verification.verdict_engine import VerdictEngine


class EvidenceLensTests(unittest.TestCase):

    def test_fallback_claim_extraction(self):
        claims = extract_claims(
            "The event happened in Chennai. It occurred in 2026.",
            use_llm=False,
        )
        self.assertEqual(len(claims), 2)

    def test_supported_verdict(self):
        engine = VerdictEngine()
        result = engine.verify(
            AtomicClaim("C1", "The study was published in 2026."),
            [
                EvidenceItem(
                    "Source A", "2026-01-01",
                    "The study was published in 2026.",
                    "supports", 0.95, 0.95
                ),
                EvidenceItem(
                    "Source B", "2026-01-02",
                    "The publication occurred in 2026.",
                    "supports", 0.90, 0.90
                ),
            ],
        )
        self.assertEqual(result.verdict, Verdict.SUPPORTED)

    def test_abstention(self):
        engine = VerdictEngine()
        result = engine.verify(
            AtomicClaim("C1", "Something happened."),
            [
                EvidenceItem(
                    "Weak", "2026",
                    "Possibly related.",
                    "supports", 0.10, 0.20
                )
            ],
        )
        self.assertEqual(result.verdict, Verdict.INSUFFICIENT)

    def test_mixed(self):
        engine = VerdictEngine()
        result = engine.verify(
            AtomicClaim("C1", "A claim."),
            [
                EvidenceItem("A", "2026", "supports", "supports", 0.95, 0.95),
                EvidenceItem("B", "2026", "contradicts", "contradicts", 0.95, 0.95),
            ],
        )
        self.assertEqual(result.verdict, Verdict.MIXED)


if __name__ == "__main__":
    unittest.main()
