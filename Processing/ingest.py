import hashlib
import mimetypes
import time
from pathlib import Path

from Core.models import Claim, MediaType


def detect_media_type(raw_input: str) -> MediaType:
    path = Path(raw_input)
    if path.exists() and path.is_file():
        guess, _ = mimetypes.guess_type(str(path))
    else:
        guess, _ = mimetypes.guess_type(raw_input)

    if guess:
        if guess.startswith("image"):
            return MediaType.IMAGE
        if guess.startswith("audio"):
            return MediaType.AUDIO
        if guess.startswith("video"):
            return MediaType.VIDEO
    return MediaType.TEXT


def make_claim_id(raw_input: str, caption: str = "") -> str:
    value = f"{raw_input}|{caption}|{time.time_ns()}"
    return hashlib.sha256(value.encode("utf-8")).hexdigest()[:16]


def ingest(
    raw_input: str,
    claimed_caption: str = "",
    media_type: MediaType | None = None,
) -> Claim:
    selected = media_type or detect_media_type(raw_input)
    caption = claimed_caption.strip() or raw_input.strip()
    return Claim(
        raw_input=raw_input,
        media_type=selected,
        claimed_caption=caption,
        claim_id=make_claim_id(raw_input, caption),
    )
