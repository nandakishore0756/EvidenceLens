from pathlib import Path

from Core.models import Claim, MediaType


def perceptual_hash(path: str) -> str | None:
    try:
        import imagehash
        from PIL import Image
        return str(imagehash.phash(Image.open(path)))
    except Exception:
        return None


def ocr_image(path: str) -> str | None:
    try:
        import pytesseract
        from PIL import Image
        text = pytesseract.image_to_string(Image.open(path))
        return text.strip() or None
    except Exception:
        return None


def transcribe_audio(path: str) -> str | None:
    try:
        import whisper
        model = whisper.load_model("base")
        return model.transcribe(path).get("text", "").strip() or None
    except Exception:
        return None


def fingerprint(claim: Claim) -> dict:
    result = {
        "claim_id": claim.claim_id,
        "media_type": claim.media_type.value,
        "perceptual_hash": None,
        "ocr_text": None,
        "audio_transcript": None,
    }

    path = Path(claim.raw_input)
    if claim.media_type in {MediaType.IMAGE, MediaType.VIDEO} and path.exists():
        result["perceptual_hash"] = perceptual_hash(str(path))
        if claim.media_type == MediaType.IMAGE:
            result["ocr_text"] = ocr_image(str(path))

    if claim.media_type in {MediaType.AUDIO, MediaType.VIDEO} and path.exists():
        result["audio_transcript"] = transcribe_audio(str(path))

    return result
