import json
from datetime import datetime
from pathlib import Path

from Core.models import (
    ProvenanceEdge,
    ProvenanceGraphResult,
    ProvenanceNode,
)

PROVENANCE_PATH = Path(__file__).resolve().parents[1] / "Data" / "provenance.json"


def load_sightings(claim_id: str) -> list[dict]:
    if not PROVENANCE_PATH.exists():
        return []
    with PROVENANCE_PATH.open("r", encoding="utf-8") as f:
        data = json.load(f)
    if isinstance(data, dict):
        return data.get(claim_id, [])
    return []


def build_provenance_graph(claim_id: str, claimed_caption: str) -> ProvenanceGraphResult:
    result = ProvenanceGraphResult(claim_id=claim_id)

    sightings = load_sightings(claim_id)
    sightings = sorted(sightings, key=lambda x: x.get("first_seen", ""))

    for i, sighting in enumerate(sightings):
        raw_date = sighting.get("first_seen")
        try:
            dt = datetime.fromisoformat(raw_date) if raw_date else None
        except ValueError:
            dt = None

        result.nodes.append(
            ProvenanceNode(
                node_id=f"sighting_{i}",
                url=sighting.get("url"),
                caption=sighting.get("caption", ""),
                first_seen=dt,
                platform=sighting.get("platform"),
            )
        )

    current = ProvenanceNode(
        node_id="current",
        url=None,
        caption=claimed_caption,
        first_seen=datetime.utcnow(),
        platform="current submission",
    )
    result.nodes.append(current)

    for i in range(len(result.nodes) - 1):
        result.edges.append(
            ProvenanceEdge(
                src_node_id=result.nodes[i].node_id,
                dst_node_id=result.nodes[i + 1].node_id,
                relation="reposted_by",
            )
        )

    result.earliest_node_id = (
        result.nodes[0].node_id if sightings else "current"
    )
    return result
