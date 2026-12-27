"""
Image deepfake detection using dima806/deepfake_vs_real_image_detection (ViT-based).
Returns REAL or FAKE with confidence score.
"""
import logging
import time
from pathlib import Path
from typing import Dict, Any

from PIL import Image

from app.ml.model_manager import get_model, get_model_error, MODEL_INFO

logger = logging.getLogger(__name__)

ALLOWED_EXTENSIONS = {".jpg", ".jpeg", ".png", ".webp"}
MAX_SIZE_BYTES = 50 * 1024 * 1024  # 50 MB

MODEL_KEY = "image_deepfake"
# The model uses these label names — map them to our canonical result
FAKE_LABELS = {"fake", "deepfake", "ai", "generated", "label_0"}
REAL_LABELS = {"real", "authentic", "human", "label_1"}


def detect_image(file_path: str) -> Dict[str, Any]:
    path = Path(file_path)
    if path.suffix.lower() not in ALLOWED_EXTENSIONS:
        return _error(f"Unsupported file type: {path.suffix}. Allowed: {', '.join(ALLOWED_EXTENSIONS)}")

    file_size = path.stat().st_size
    if file_size > MAX_SIZE_BYTES:
        return _error(f"File too large: {file_size / 1024 / 1024:.1f} MB. Maximum: 50 MB")

    start = time.time()
    try:
        image = Image.open(file_path).convert("RGB")
    except Exception as e:
        return _error(f"Could not open image: {e}")

    pipe = get_model(MODEL_KEY)
    if pipe is None:
        err = get_model_error(MODEL_KEY)
        return _model_unavailable(err)

    try:
        predictions = pipe(image)
        elapsed = time.time() - start

        # predictions: list of {"label": "...", "score": float}
        top = max(predictions, key=lambda x: x["score"])
        label_lower = top["label"].lower()

        # Determine real vs fake
        if any(f in label_lower for f in FAKE_LABELS):
            result = "FAKE"
            confidence = top["score"]
        elif any(r in label_lower for r in REAL_LABELS):
            result = "REAL"
            confidence = top["score"]
        else:
            # Fallback: treat label_0 as FAKE, label_1 as REAL per model card
            if "0" in label_lower:
                result = "FAKE"
            else:
                result = "REAL"
            confidence = top["score"]

        all_labels = {p["label"].upper(): round(p["score"] * 100, 2) for p in predictions}

        return {
            "success": True,
            "result": result,
            "confidence": round(confidence * 100, 2),
            "all_scores": all_labels,
            "raw_label": top["label"],
            "processing_time": round(elapsed, 3),
            "model": MODEL_INFO[MODEL_KEY]["model_id"],
            "model_description": MODEL_INFO[MODEL_KEY]["description"],
            "image_size": f"{image.width}x{image.height}",
            "limitations": [
                "Model was trained on CIFAKE dataset; performance may vary on out-of-distribution images.",
                "High confidence does not guarantee correctness — always treat results as a probabilistic indicator.",
                "GAN-based deepfakes and advanced face-swap techniques may not be reliably detected.",
            ],
        }
    except Exception as e:
        logger.exception("Image detection failed")
        return _error(f"Detection failed: {str(e)}")


def _error(msg: str) -> Dict[str, Any]:
    return {"success": False, "error": msg}


def _model_unavailable(err: str) -> Dict[str, Any]:
    return {
        "success": False,
        "error": "Detection model is not available. It may still be downloading or encountered an error.",
        "model_error": err,
        "result": "UNAVAILABLE",
        "limitations": [
            "Model could not be loaded. Check your internet connection and disk space.",
            f"Error detail: {err}",
        ],
    }
