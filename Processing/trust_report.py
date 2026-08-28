from Core.models import (
    ClaimVerification,
    DriftAnalysisResult,
    ImageAnalysis,
    ProvenanceGraphResult,
    SteelmanResult,
    TrustReport,
    Verdict,
)


def authenticity_score(fingerprint: dict, image: ImageAnalysis | None) -> float:
    score = 0.5
    if fingerprint.get("perceptual_hash"):
        score += 0.25
    if fingerprint.get("ocr_text") is not None:
        score += 0.10
    if image and image.available and not image.context_mismatch:
        score += 0.10
    return min(1.0, score)


def attribution_score(provenance: ProvenanceGraphResult) -> float:
    if not provenance.nodes:
        return 0.0
    known = sum(1 for n in provenance.nodes if n.url)
    return min(1.0, known / len(provenance.nodes) + (0.1 if provenance.earliest_node_id != "current" else 0.0))


def context_fidelity_score(drift: DriftAnalysisResult) -> float:
    return round(max(0.0, min(1.0, 1.0 - drift.overall_drift)), 3)


def corroboration_score(provenance: ProvenanceGraphResult) -> float:
    platforms = {n.platform for n in provenance.nodes if n.platform and n.platform != "current submission"}
    return min(1.0, len(platforms) / 3.0)


def build_trust_report(
    claim_id: str,
    claims: list[ClaimVerification],
    fingerprint: dict,
    provenance: ProvenanceGraphResult,
    drift: DriftAnalysisResult,
    steelman: SteelmanResult,
    image: ImageAnalysis | None,
    ledger_hash: str | None,
) -> TrustReport:
    if not claims:
        overall = Verdict.INSUFFICIENT
        confidence = 0.0
    else:
        verdicts = [c.verdict for c in claims]
        confidence = sum(c.confidence for c in claims) / len(claims)

        if all(v == Verdict.SUPPORTED for v in verdicts):
            overall = Verdict.SUPPORTED
        elif all(v == Verdict.CONTRADICTED for v in verdicts):
            overall = Verdict.CONTRADICTED
        elif any(v == Verdict.MIXED for v in verdicts):
            overall = Verdict.MIXED
        elif Verdict.SUPPORTED in verdicts and Verdict.CONTRADICTED in verdicts:
            overall = Verdict.MIXED
        else:
            overall = Verdict.INSUFFICIENT

    auth = authenticity_score(fingerprint, image)
    attr = attribution_score(provenance)
    fidelity = context_fidelity_score(drift)
    corroboration = corroboration_score(provenance)

    credibility_score = (
        (auth * 0.25) +
        (attr * 0.20) +
        (fidelity * 0.30) +
        (corroboration * 0.25)
    )

    credibility_score = round(
        max(0.0, min(1.0, credibility_score)),
        3
    )

        # ---------------------------------------------------------
    # NEW: Individual claim credibility
    # ---------------------------------------------------------

    claim_credibility = []

    for c in claims:
        support = max(0.0, min(1.0, c.support_score))
        contradiction = max(0.0, min(1.0, c.contradiction_score))
        confidence_value = max(0.0, min(1.0, c.confidence))

        # Supporting evidence increases credibility.
        # Contradicting evidence decreases it.
        score = (
            (support * 0.45) +
            (confidence_value * 0.55) -
            (contradiction * 0.30)
        )

        score = max(0.0, min(1.0, score))

        claim_credibility.append({
            "claim_id": c.claim_id,
            "claim": c.claim_text,
            "credibility": round(score, 3),
            "support": round(support, 3),
            "contradiction": round(contradiction, 3),
            "confidence": round(confidence_value, 3),
            "verdict": c.verdict.value,
        })

    narrative = (
        f"Overall verdict: {overall.value}. "
        f"Confidence: {confidence:.2f}. "
        f"Authenticity: {auth:.2f}; attribution: {attr:.2f}; "
        f"context fidelity: {fidelity:.2f}; corroboration: {corroboration:.2f}."
    )

    return TrustReport(
    claim_id=claim_id,
    overall_verdict=overall,
    overall_confidence=confidence,

    # NEW
    credibility_score=credibility_score,
    claim_credibility=claim_credibility,

    authenticity=auth,
    attribution=attr,
    context_fidelity=fidelity,
    corroboration=corroboration,

    claims=claims,
    case_for=steelman.case_for,
    case_against=steelman.case_against,
    key_tensions=steelman.key_tensions,

    drift_scores=[
        {
            "dimension": s.dimension,
            "score": round(s.score, 3),
            "explanation": s.explanation
        }
        for s in drift.scores
    ],

    provenance_summary=[
        {
            "node_id": n.node_id,
            "platform": n.platform,
            "caption": n.caption,
            "first_seen": (
                n.first_seen.isoformat()
                if n.first_seen else None
            ),
            "url": n.url,
        }
        for n in provenance.nodes
    ],

    earliest_known_node_id=provenance.earliest_node_id,
    narrative=narrative,
    evidence_ledger_hash=ledger_hash,
    image_analysis=image,
)
