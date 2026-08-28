from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Optional


class MediaType(str, Enum):
    TEXT = "text"
    IMAGE = "image"
    AUDIO = "audio"
    VIDEO = "video"


class Verdict(str, Enum):
    SUPPORTED = "supported"
    CONTRADICTED = "contradicted"
    MIXED = "mixed"
    INSUFFICIENT = "insufficient evidence"


@dataclass
class Claim:
    raw_input: str
    media_type: MediaType
    claimed_caption: str = ""
    submitted_at: datetime = field(default_factory=datetime.utcnow)
    claim_id: str = ""


@dataclass
class AtomicClaim:
    claim_id: str
    text: str
    importance: float = 1.0


@dataclass
class EvidenceItem:
    source: str
    date: str
    quote: str
    stance: str = "unrelated"
    similarity: float = 0.0
    reliability: float = 0.5
    url: Optional[str] = None


@dataclass
class ImageAnalysis:
    available: bool = False
    perceptual_hash: Optional[str] = None
    reused: bool = False
    context_mismatch: bool = False
    similarity_score: float = 0.0
    confidence: float = 0.0
    matched_reference: Optional[str] = None
    explanation: str = ""


@dataclass
class ProvenanceNode:
    node_id: str
    url: Optional[str]
    caption: str
    first_seen: Optional[datetime]
    platform: Optional[str] = None


@dataclass
class ProvenanceEdge:
    src_node_id: str
    dst_node_id: str
    relation: str


@dataclass
class ProvenanceGraphResult:
    claim_id: str
    nodes: list[ProvenanceNode] = field(default_factory=list)
    edges: list[ProvenanceEdge] = field(default_factory=list)
    earliest_node_id: Optional[str] = None


@dataclass
class DriftScore:
    dimension: str
    score: float
    explanation: str


@dataclass
class DriftAnalysisResult:
    claim_id: str
    scores: list[DriftScore] = field(default_factory=list)

    @property
    def overall_drift(self) -> float:
        if not self.scores:
            return 0.0
        return sum(s.score for s in self.scores) / len(self.scores)


@dataclass
class SteelmanResult:
    claim_id: str
    case_for: str
    case_against: str
    key_tensions: list[str] = field(default_factory=list)


@dataclass
class ClaimVerification:
    claim_id: str
    claim_text: str
    verdict: Verdict
    confidence: float
    support_score: float
    contradiction_score: float
    supporting_evidence: list[EvidenceItem] = field(default_factory=list)
    contradicting_evidence: list[EvidenceItem] = field(default_factory=list)
    explanation: str = ""


@dataclass
class TrustReport:
    claim_id: str
    overall_verdict: Verdict
    overall_confidence: float

    # Trust dimensions
    authenticity: float
    attribution: float
    context_fidelity: float
    corroboration: float

    # NEW: overall credibility score
    credibility_score: float = 0.0

    # NEW: credibility of individual claims
    claim_credibility: list[dict] = field(default_factory=list)

    claims: list[ClaimVerification] = field(default_factory=list)
    case_for: str = ""
    case_against: str = ""
    key_tensions: list[str] = field(default_factory=list)
    drift_scores: list[dict] = field(default_factory=list)
    provenance_summary: list[dict] = field(default_factory=list)
    earliest_known_node_id: Optional[str] = None
    narrative: str = ""
    evidence_ledger_hash: Optional[str] = None
    image_analysis: Optional[ImageAnalysis] = None
    claims: list[ClaimVerification] = field(default_factory=list)
    case_for: str = ""
    case_against: str = ""
    key_tensions: list[str] = field(default_factory=list)
    drift_scores: list[dict] = field(default_factory=list)
    provenance_summary: list[dict] = field(default_factory=list)
    earliest_known_node_id: Optional[str] = None
    narrative: str = ""
    evidence_ledger_hash: Optional[str] = None
    image_analysis: Optional[ImageAnalysis] = None

    def as_dict(self) -> dict:
        def evidence_dict(e):
            return {
                "source": e.source,
                "date": e.date,
                "quote": e.quote,
                "stance": e.stance,
                "similarity": round(e.similarity, 3),
                "reliability": round(e.reliability, 3),
                "url": e.url,
            }

        return {
            "claim_id": self.claim_id,
            "overall_verdict": self.overall_verdict.value,
            "overall_confidence": round(self.overall_confidence, 3),

            # NEW credibility information
            "credibility_score": round(self.credibility_score, 3),

            "trust_scores": {
                "authenticity": round(self.authenticity, 3),
                "attribution": round(self.attribution, 3),
                "context_fidelity": round(self.context_fidelity, 3),
                "corroboration": round(self.corroboration, 3),
            },
            "claims": [
                {
                    "claim_id": c.claim_id,
                    "claim_text": c.claim_text,
                    "verdict": c.verdict.value,
                    "confidence": round(c.confidence, 3),
                    "support_score": round(c.support_score, 3),
                    "contradiction_score": round(c.contradiction_score, 3),
                    "supporting_evidence": [evidence_dict(e) for e in c.supporting_evidence],
                    "contradicting_evidence": [evidence_dict(e) for e in c.contradicting_evidence],
                    "explanation": c.explanation,
                }
                for c in self.claims
            ],
            "claim_credibility": self.claim_credibility,
            "case_for": self.case_for,
            "case_against": self.case_against,
            "key_tensions": self.key_tensions,
            "drift_scores": self.drift_scores,
            "provenance_summary": self.provenance_summary,
            "earliest_known_node_id": self.earliest_known_node_id,
            "narrative": self.narrative,
            "evidence_ledger_hash": self.evidence_ledger_hash,
            "image_analysis": None if self.image_analysis is None else {
                "available": self.image_analysis.available,
                "perceptual_hash": self.image_analysis.perceptual_hash,
                "reused": self.image_analysis.reused,
                "context_mismatch": self.image_analysis.context_mismatch,
                "similarity_score": round(self.image_analysis.similarity_score, 3),
                "confidence": round(self.image_analysis.confidence, 3),
                "matched_reference": self.image_analysis.matched_reference,
                "explanation": self.image_analysis.explanation,
            },
        }
