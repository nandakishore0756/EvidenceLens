import json
import math
from pathlib import Path

from Core.models import ImageAnalysis

REFERENCE_INDEX = Path(__file__).resolve().parents[1] / "reference_media" / "index.json"


def hamming_hex(a: str, b: str) -> int:
    if not a or not b:
        return 999
    try:
        return sum(bin(int(x, 16) ^ int(y, 16)).count("1") for x, y in zip(a, b))
    except ValueError:
        return 999


def load_reference_index() -> list[dict]:
    if not REFERENCE_INDEX.exists():
        return []
    with REFERENCE_INDEX.open("r", encoding="utf-8") as f:
        return json.load(f)


def phash_image(path: str) -> str | None:
    try:
        import imagehash
        from PIL import Image
        return str(imagehash.phash(Image.open(path)))
    except Exception:
        return None


def analyze_image(image_path: str, claimed_caption: str = "") -> ImageAnalysis:
    path = Path(image_path)
    if not path.exists() or not path.is_file():
        return ImageAnalysis(
            available=False,
            explanation="No local image file was supplied."
        )

    current_hash = phash_image(str(path))
    if not current_hash:
        return ImageAnalysis(
            available=False,
            explanation="Image analysis dependencies are unavailable or the file could not be decoded."
        )

    best = None
    best_distance = 999
    for ref in load_reference_index():
        distance = hamming_hex(current_hash, ref.get("phash", ""))
        if distance < best_distance:
            best_distance = distance
            best = ref

    if best is None:
        return ImageAnalysis(
            available=True,
            perceptual_hash=current_hash,
            explanation="No reference image was available for comparison."
        )

    # 64-bit pHash: <= 8 is treated as a strong reuse candidate.
    reused = best_distance <= 8
    similarity = max(0.0, 1.0 - best_distance / 64.0)

    reference_caption = best.get("caption", "")
    caption_words = set(claimed_caption.lower().split())
    reference_words = set(reference_caption.lower().split())
    overlap = len(caption_words & reference_words) / max(1, len(caption_words))
    mismatch = reused and overlap < 0.20

    confidence = min(1.0, similarity * (1.0 if reused else 0.5))
    explanation = (
        f"Closest reference distance={best_distance}; "
        f"similarity={similarity:.2f}. "
        + ("Likely reused. " if reused else "No strong reuse match. ")
        + ("Caption/context mismatch flagged." if mismatch else "No strong caption mismatch detected.")
    )

    return ImageAnalysis(
        available=True,
        perceptual_hash=current_hash,
        reused=reused,
        context_mismatch=mismatch,
        similarity_score=similarity,
        confidence=confidence,
        matched_reference=best.get("id"),
        explanation=explanation,
    )
