from Core.models import DriftAnalysisResult, DriftScore, ProvenanceGraphResult
from Processing.llm_client import call_llm_json, LLMUnavailable

DIMENSIONS = ["time", "location", "actors", "causality", "framing"]

SYSTEM_PROMPT = """
Compare ORIGINAL context and CURRENT claim.
Score drift independently on time, location, actors, causality and framing.
0.0 means consistent; 1.0 means complete contradiction.
Return only JSON:
{"scores":[
 {"dimension":"time","score":0.0,"explanation":"..."},
 {"dimension":"location","score":0.0,"explanation":"..."},
 {"dimension":"actors","score":0.0,"explanation":"..."},
 {"dimension":"causality","score":0.0,"explanation":"..."},
 {"dimension":"framing","score":0.0,"explanation":"..."}
]}
"""


def heuristic_scores(original: str, current: str) -> list[DriftScore]:
    if not original:
        return [DriftScore(d, 0.0, "No earlier context was found.") for d in DIMENSIONS]

    old = set(original.lower().split())
    new = set(current.lower().split())
    overlap = len(old & new) / max(1, len(new))
    drift = round(max(0.0, min(1.0, 1.0 - overlap)), 3)

    return [
        DriftScore(
            d,
            drift,
            "Heuristic comparison used because the LLM was unavailable."
        )
        for d in DIMENSIONS
    ]


def analyze_drift(
    provenance: ProvenanceGraphResult,
    current_claim: str,
    use_llm: bool = True,
) -> DriftAnalysisResult:
    earliest = next(
        (n for n in provenance.nodes if n.node_id == provenance.earliest_node_id),
        None,
    )
    original = earliest.caption if earliest else ""

    if not original:
        return DriftAnalysisResult(
            provenance.claim_id,
            [DriftScore(d, 0.0, "No prior context available.") for d in DIMENSIONS],
        )

    if not use_llm:
        return DriftAnalysisResult(provenance.claim_id, heuristic_scores(original, current_claim))

    try:
        raw = call_llm_json(
            SYSTEM_PROMPT,
            f"ORIGINAL:\n{original}\n\nCURRENT:\n{current_claim}",
        )
        scores = []
        for item in raw.get("scores", []):
            dimension = item.get("dimension")
            if dimension not in DIMENSIONS:
                continue
            scores.append(
                DriftScore(
                    dimension,
                    max(0.0, min(1.0, float(item.get("score", 0.0)))),
                    str(item.get("explanation", "")),
                )
            )
        if len(scores) == len(DIMENSIONS):
            return DriftAnalysisResult(provenance.claim_id, scores)
    except (LLMUnavailable, ValueError, TypeError):
        pass

    return DriftAnalysisResult(provenance.claim_id, heuristic_scores(original, current_claim))
