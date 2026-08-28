# EvidenceLens

**Multimodal Claim Verification & Provenance Workbench**

EvidenceLens accepts a textual claim or local media reference and produces:
- atomic factual claims;
- evidence retrieved from a local corpus using TF-IDF + cosine similarity;
- support/contradiction scoring;
- image reuse/context signals when image analysis is available;
- provenance history;
- five-dimensional context drift analysis;
- adversarial steelman (case FOR / AGAINST);
- decomposed trust scores;
- a reproducible SHA-256 evidence ledger;
- a browser workbench.

## Architecture

```text
Frontend/index.html
        |
        | HTTP
        v
Core/api.py
        |
        v
Core/pipeline.py
        |
        +--> Processing/ingest.py
        +--> verification/claim_extractor.py
        +--> Processing/fingerprinting.py
        +--> verification/evidence_retrieval.py
        +--> verification/image_forensics.py
        +--> verification/verdict_engine.py
        +--> Processing/provenance_graph.py
        +--> Processing/drift_analysis.py
        +--> Processing/steelman.py
        +--> Processing/trust_report.py
        +--> Processing/ledger.py
        |
        v
Data/
reference_media/
```

## Setup

From the project root:

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r config/requirements.txt
```

Optional local LLM:

```bash
ollama pull llama3.1
ollama serve
```

## Start API

```bash
export PYTHONPATH="$PWD"
python3 -m uvicorn Core.api:app --reload --port 8000
```

Or:

```bash
bash config/run.sh
```

Then open:

```text
Frontend/index.html
```

## CLI

```bash
export PYTHONPATH="$PWD"

python3 config/cli.py \
  "Scientists published a new study in July 2026." \
  --type text \
  --no-llm
```

## Notes

The evidence and provenance data included here are **demo/local corpus data**. The reverse-search layer is not a live Google/TinEye service. For production, connect provenance search to a real indexed corpus or approved search API.

Image analysis is optional. If Pillow/imagehash are unavailable, the application continues with a clear unavailable status.

The LLM is optional. If Ollama is unavailable, claim extraction, drift analysis and steelman use deterministic fallbacks so the application remains runnable.
