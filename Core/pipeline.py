from dataclasses import asdict

from Core.models import MediaType, TrustReport
from Processing.ingest import ingest
from Processing.fingerprinting import fingerprint
from Processing.provenance_graph import build_provenance_graph
from Processing.drift_analysis import analyze_drift
from Processing.steelman import run_steelman
from Processing.trust_report import build_trust_report
from Processing.ledger import record_evidence
from verification.claim_extractor import extract_claims
from verification.evidence_retrieval import retrieve_evidence
from verification.image_forensics import analyze_image
from verification.verdict_engine import VerdictEngine


def verify(
    raw_input: str,
    claimed_caption: str = "",
    media_type: MediaType | None = None,
    use_llm: bool = True,
) -> TrustReport:
    claim = ingest(raw_input, claimed_caption, media_type)

    # 1. Fingerprinting
    fp = fingerprint(claim)

    # 2. Atomic claim extraction
    claim_text = claim.claimed_caption or claim.raw_input
    atomic_claims = extract_claims(claim_text, use_llm=use_llm)

    # 3. Evidence retrieval + optional image analysis
    image_result = None
    if claim.media_type == MediaType.IMAGE:
        image_result = analyze_image(claim.raw_input, claim.claimed_caption)

    engine = VerdictEngine()
    claim_results = []

    for atomic in atomic_claims:
        evidence = retrieve_evidence(atomic)
        claim_results.append(
            engine.verify(
                atomic,
                evidence,
                image=image_result,
            )
        )

    # 4. Provenance
    provenance = build_provenance_graph(
        claim.claim_id,
        claim.claimed_caption,
    )

    # 5. Drift
    drift = analyze_drift(
        provenance,
        claim.claimed_caption,
        use_llm=use_llm,
    )

    # 6. Steelman
    steelman = run_steelman(
        claim,
        provenance,
        drift,
        use_llm=use_llm,
    )

    # 7. Immutable evidence bundle
    bundle = {
        "claim": asdict(claim),
        "fingerprint": fp,
        "atomic_claims": [asdict(c) for c in atomic_claims],
        "claim_results": [asdict(c) for c in claim_results],
        "provenance": asdict(provenance),
        "drift": asdict(drift),
        "steelman": asdict(steelman),
        "image_analysis": asdict(image_result) if image_result else None,
    }

    ledger_hash = record_evidence(claim.claim_id, bundle)

    return build_trust_report(
        claim_id=claim.claim_id,
        claims=claim_results,
        fingerprint=fp,
        provenance=provenance,
        drift=drift,
        steelman=steelman,
        image=image_result,
        ledger_hash=ledger_hash,
    )
