import hashlib
import json
import sqlite3
from datetime import datetime
from pathlib import Path

DB_PATH = Path(__file__).resolve().parents[1] / "evidence_ledger.sqlite3"


def connect():
    conn = sqlite3.connect(DB_PATH)
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS ledger_entries (
            entry_hash TEXT PRIMARY KEY,
            claim_id TEXT NOT NULL,
            created_at TEXT NOT NULL,
            evidence_json TEXT NOT NULL
        )
        """
    )
    return conn


def record_evidence(claim_id: str, evidence_bundle: dict) -> str:
    payload = json.dumps(evidence_bundle, sort_keys=True, default=str)
    digest = hashlib.sha256(payload.encode("utf-8")).hexdigest()
    created = datetime.utcnow().isoformat()

    conn = connect()
    with conn:
        conn.execute(
            "INSERT OR IGNORE INTO ledger_entries(entry_hash, claim_id, created_at, evidence_json) VALUES(?,?,?,?)",
            (digest, claim_id, created, payload),
        )
    conn.close()
    return digest


def fetch_evidence(entry_hash: str):
    conn = connect()
    row = conn.execute(
        "SELECT claim_id, created_at, evidence_json FROM ledger_entries WHERE entry_hash=?",
        (entry_hash,),
    ).fetchone()
    conn.close()

    if row is None:
        return None

    return {
        "claim_id": row[0],
        "created_at": row[1],
        "evidence": json.loads(row[2]),
    }


def verify_entry_integrity(entry_hash: str) -> bool:
    record = fetch_evidence(entry_hash)
    if record is None:
        return False
    payload = json.dumps(record["evidence"], sort_keys=True, default=str)
    return hashlib.sha256(payload.encode("utf-8")).hexdigest() == entry_hash
