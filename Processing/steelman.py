from Core.models import Claim, DriftAnalysisResult, ProvenanceGraphResult, SteelmanResult
from Processing.llm_client import call_llm_json, LLMUnavailable

SYSTEM_PROMPT = """
You are an even-handed evidence analyst.
Construct:
1. strongest good-faith case FOR the claim;
2. strongest good-faith case AGAINST the claim;
3. key factual tension points.

Use only supplied evidence. Do not invent facts.
Return only:
{"case_for":"...","case_against":"...","key_tensions":["..."]}
"""


def run_steelman(
    claim: Claim,
    provenance: ProvenanceGraphResult,
    drift: DriftAnalysisResult,
    use_llm: bool = True,
) -> SteelmanResult:
    evidence_lines = []
    for node in provenance.nodes:
        evidence_lines.append(
            f"{node.node_id}: {node.caption} | {node.platform or 'unknown'} | {node.first_seen}"
        )
    evidence = "\n".join(evidence_lines)

    if use_llm:
        try:
            raw = call_llm_json(
                SYSTEM_PROMPT,
                f"CLAIM:\n{claim.claimed_caption}\n\nPROVENANCE:\n{evidence}\n\nDRIFT:\n"
                + "\n".join(f"{s.dimension}: {s.score} - {s.explanation}" for s in drift.scores),
            )
            return SteelmanResult(
                claim_id=claim.claim_id,
                case_for=str(raw.get("case_for", "")),
                case_against=str(raw.get("case_against", "")),
                key_tensions=list(raw.get("key_tensions", [])),
            )
        except (LLMUnavailable, ValueError, TypeError):
            pass

    return SteelmanResult(
        claim_id=claim.claim_id,
        case_for="The current claim is consistent with the available evidence where no meaningful drift or contradiction was detected.",
        case_against="The claim should not be treated as definitive where provenance is missing or context drift is present.",
        key_tensions=[
            "The strength of the conclusion depends on the quality and independence of the available evidence.",
            f"Average context drift is {drift.overall_drift:.2f}.",
        ],
    )
