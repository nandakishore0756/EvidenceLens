import json
import re

from Core.models import AtomicClaim
from Processing.llm_client import call_llm_json, LLMUnavailable

SYSTEM_PROMPT = """
You are the claim extraction component of EvidenceLens.

Decompose the supplied post into atomic, factual, independently checkable claims.

Rules:
- Preserve names, dates, places, quantities and causal language.
- One claim should express one factual assertion.
- Exclude opinions, emotions, questions, slogans and predictions.
- Do not invent facts.
- If the input contains no checkable factual assertion, return an empty list.

Return ONLY valid JSON:
{
  "claims": [
    {"text": "...", "importance": 1.0}
  ]
}
"""


def fallback_extract(text: str) -> list[AtomicClaim]:
    sentences = re.split(r"(?<=[.!?])\s+", text.strip())
    result = []
    for sentence in sentences:
        sentence = sentence.strip()
        if not sentence or sentence.endswith("?"):
            continue
        result.append(
            AtomicClaim(
                claim_id=f"C{len(result) + 1}",
                text=sentence,
                importance=1.0,
            )
        )
    if not result and text.strip():
        result.append(AtomicClaim("C1", text.strip(), 1.0))
    return result


def extract_claims(text: str, use_llm: bool = True) -> list[AtomicClaim]:
    text = (text or "").strip()
    if not text:
        return []

    if not use_llm:
        return fallback_extract(text)

    try:
        raw = call_llm_json(SYSTEM_PROMPT, f"POST:\n{text}")
        items = raw.get("claims", [])
        claims = []
        for i, item in enumerate(items):
            claim_text = str(item.get("text", "")).strip()
            if not claim_text:
                continue
            importance = max(0.0, min(1.0, float(item.get("importance", 1.0))))
            claims.append(AtomicClaim(f"C{i + 1}", claim_text, importance))
        return claims or fallback_extract(text)
    except (LLMUnavailable, ValueError, TypeError, json.JSONDecodeError):
        return fallback_extract(text)
