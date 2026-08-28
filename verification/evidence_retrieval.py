import json
import math
import re
from pathlib import Path
from collections import Counter

from Core.models import AtomicClaim, EvidenceItem

CORPUS_PATH = Path(__file__).resolve().parents[1] / "Data" / "evidence_corpus.json"


def tokenize(text: str) -> list[str]:
    return re.findall(r"[a-zA-Z0-9']+", text.lower())


def load_corpus() -> list[dict]:
    with CORPUS_PATH.open("r", encoding="utf-8") as f:
        return json.load(f)


def tfidf_vectors(documents: list[list[str]]) -> list[dict[str, float]]:
    n = len(documents)
    df = Counter()
    for tokens in documents:
        df.update(set(tokens))

    vectors = []
    for tokens in documents:
        counts = Counter(tokens)
        total = max(1, len(tokens))
        vector = {}
        for term, count in counts.items():
            idf = math.log((1 + n) / (1 + df[term])) + 1
            vector[term] = (count / total) * idf
        vectors.append(vector)
    return vectors


def cosine(a: dict[str, float], b: dict[str, float]) -> float:
    if not a or not b:
        return 0.0
    dot = sum(a[k] * b.get(k, 0.0) for k in a)
    na = math.sqrt(sum(v * v for v in a.values()))
    nb = math.sqrt(sum(v * v for v in b.values()))
    return dot / (na * nb) if na and nb else 0.0


def keyword_stance(claim: str, evidence: str) -> str:
    c = set(tokenize(claim))
    e = set(tokenize(evidence))
    overlap = len(c & e)

    lower = evidence.lower()
    contradiction_markers = [
        "false", "incorrect", "not true", "did not", "never happened",
        "misleading", "debunked", "wrong date", "old photograph",
    ]
    support_markers = [
        "confirmed", "reported", "according to", "found", "shows",
        "occurred", "recorded", "verified",
    ]

    if any(x in lower for x in contradiction_markers):
        return "contradicts"
    if any(x in lower for x in support_markers) and overlap >= 2:
        return "supports"
    if overlap >= 4:
        return "supports"
    return "unrelated"


def retrieve_evidence(
    claim: AtomicClaim,
    top_k: int = 5,
    min_similarity: float = 0.05,
) -> list[EvidenceItem]:
    corpus = load_corpus()
    texts = [str(item.get("text", "")) for item in corpus]
    docs = [tokenize(x) for x in texts]
    query = tokenize(claim.text)

    vectors = tfidf_vectors(docs + [query])
    query_vector = vectors[-1]

    scored = []
    for item, vector in zip(corpus, vectors[:-1]):
        similarity = cosine(query_vector, vector)
        if similarity < min_similarity:
            continue

        stance = item.get("stance") or keyword_stance(claim.text, item.get("text", ""))
        scored.append(
            EvidenceItem(
                source=item.get("source", "Unknown source"),
                date=item.get("date", ""),
                quote=item.get("text", ""),
                stance=stance,
                similarity=similarity,
                reliability=float(item.get("reliability", 0.5)),
                url=item.get("url"),
            )
        )

    scored.sort(key=lambda e: e.similarity * (0.5 + e.reliability / 2), reverse=True)
    return scored[:top_k]
