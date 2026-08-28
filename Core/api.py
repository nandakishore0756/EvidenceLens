from typing import Optional

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from Core.models import MediaType
from Core.pipeline import verify
from Processing.ledger import fetch_evidence, verify_entry_integrity

app = FastAPI(
    title="EvidenceLens",
    description="Multimodal Claim Verification & Provenance Workbench",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)


class VerifyRequest(BaseModel):
    raw_input: str
    claimed_caption: str = ""
    media_type: Optional[str] = None
    use_llm: bool = True


@app.get("/health")
def health():
    return {"status": "ok", "service": "EvidenceLens"}


@app.post("/verify")
def verify_endpoint(req: VerifyRequest):
    try:
        media_type = MediaType(req.media_type) if req.media_type else None
        report = verify(
            raw_input=req.raw_input,
            claimed_caption=req.claimed_caption,
            media_type=media_type,
            use_llm=req.use_llm,
        )
        return report.as_dict()
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Verification failed: {exc}")


@app.get("/ledger/{entry_hash}")
def ledger_entry(entry_hash: str):
    record = fetch_evidence(entry_hash)
    if record is None:
        raise HTTPException(status_code=404, detail="Ledger entry not found")
    record["integrity_verified"] = verify_entry_integrity(entry_hash)
    return record
