from Core.models import (
    AtomicClaim,
    ClaimVerification,
    EvidenceItem,
    ImageAnalysis,
    Verdict,
)


class VerdictEngine:
    MIN_CONFIDENCE = 0.55
    DECISION_MARGIN = 0.15

    def evidence_score(self, evidence: list[EvidenceItem]) -> float:
        if not evidence:
            return 0.0

        weighted = [
            max(0.0, min(1.0, e.similarity)) *
            max(0.0, min(1.0, e.reliability))
            for e in evidence
        ]
        base = sum(weighted) / len(weighted)
        unique_sources = len({e.source for e in evidence})
        bonus = min(0.20, max(0, unique_sources - 1) * 0.05)
        return min(1.0, base + bonus)

    def decide(self, support: float, contradiction: float) -> tuple[Verdict, float]:
        strongest = max(support, contradiction)

        if strongest == 0:
            return Verdict.INSUFFICIENT, 0.0

        if support >= self.MIN_CONFIDENCE and contradiction >= self.MIN_CONFIDENCE:
            return Verdict.MIXED, strongest

        if strongest < self.MIN_CONFIDENCE:
            return Verdict.INSUFFICIENT, strongest

        if support - contradiction >= self.DECISION_MARGIN:
            return Verdict.SUPPORTED, support

        if contradiction - support >= self.DECISION_MARGIN:
            return Verdict.CONTRADICTED, contradiction

        return Verdict.INSUFFICIENT, strongest

    def verify(
        self,
        claim: AtomicClaim,
        evidence: list[EvidenceItem],
        image: ImageAnalysis | None = None,
    ) -> ClaimVerification:
        supporting = [e for e in evidence if e.stance.lower() == "supports"]
        contradicting = [e for e in evidence if e.stance.lower() == "contradicts"]

        support = self.evidence_score(supporting)
        contradiction = self.evidence_score(contradicting)

        if image and image.context_mismatch:
            contradiction = min(1.0, contradiction + 0.20 * image.confidence)

        verdict, confidence = self.decide(support, contradiction)

        explanation = (
            f"Support score={support:.2f}; contradiction score={contradiction:.2f}. "
        )
        if verdict == Verdict.SUPPORTED:
            explanation += "The available evidence predominantly supports this claim."
        elif verdict == Verdict.CONTRADICTED:
            explanation += "The available evidence predominantly contradicts this claim."
        elif verdict == Verdict.MIXED:
            explanation += "There is substantial evidence on both sides."
        else:
            explanation += "Evidence is not strong enough for a definitive verdict."

        if image:
            if image.reused:
                explanation += " The image appears to match a reference asset."
            if image.context_mismatch:
                explanation += " The image's claimed context may not match its earlier context."

        return ClaimVerification(
            claim_id=claim.claim_id,
            claim_text=claim.text,
            verdict=verdict,
            confidence=confidence,
            support_score=support,
            contradiction_score=contradiction,
            supporting_evidence=supporting,
            contradicting_evidence=contradicting,
            explanation=explanation,
        )
