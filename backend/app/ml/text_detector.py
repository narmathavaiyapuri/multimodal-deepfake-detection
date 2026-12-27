"""
AI-generated text detection using openai-community/roberta-base-openai-detector.
Label mapping: "Real" = human-written, "Fake" = AI-generated (per model card).
"""
import logging
import time
from typing import Dict, Any

from app.ml.model_manager import get_model, get_model_error, MODEL_INFO

logger = logging.getLogger(__name__)
MODEL_KEY = "text_detector"
MIN_WORDS = 20
MAX_CHARS = 10000


def detect_text(text: str) -> Dict[str, Any]:
    if not text or not text.strip():
        return _error("Text cannot be empty.")

    text = text.strip()
    word_count = len(text.split())

    if word_count < MIN_WORDS:
        return {
            "success": True,
            "result": "INSUFFICIENT_TEXT",
            "confidence": None,
            "ai_probability": None,
            "human_probability": None,
            "word_count": word_count,
            "char_count": len(text),
            "warning": f"Text is too short ({word_count} words). At least {MIN_WORDS} words are needed for reliable detection.",
            "limitations": _limitations(),
        }

    if len(text) > MAX_CHARS:
        text = text[:MAX_CHARS]

    pipe = get_model(MODEL_KEY)
    if pipe is None:
        err = get_model_error(MODEL_KEY)
        return _model_unavailable(err)

    start = time.time()
    try:
        # The model truncates at 512 tokens; we pass the full text and let it handle it
        predictions = pipe(text, truncation=True, max_length=512)
        elapsed = time.time() - start

        # predictions: [{"label": "Real"/"Fake", "score": float}]
        # "Real" = human-written, "Fake" = AI-generated (per openai-community/roberta-base-openai-detector card)
        label_map = {p["label"]: p["score"] for p in predictions}

        ai_prob = label_map.get("Fake", label_map.get("LABEL_1", 0.0))
        human_prob = label_map.get("Real", label_map.get("LABEL_0", 0.0))

        # Normalize
        total = ai_prob + human_prob
        if total > 0:
            ai_prob = ai_prob / total
            human_prob = human_prob / total

        if ai_prob >= 0.5:
            result = "AI_GENERATED"
            confidence = round(ai_prob * 100, 2)
        else:
            result = "HUMAN_WRITTEN"
            confidence = round(human_prob * 100, 2)

        return {
            "success": True,
            "result": result,
            "confidence": confidence,
            "ai_probability": round(ai_prob * 100, 2),
            "human_probability": round(human_prob * 100, 2),
            "word_count": word_count,
            "char_count": len(text),
            "processing_time": round(elapsed, 3),
            "model": MODEL_INFO[MODEL_KEY]["model_id"],
            "limitations": _limitations(),
        }
    except Exception as e:
        logger.exception("Text detection failed")
        return _error(f"Detection failed: {str(e)}")


def _limitations():
    return [
        "This model was primarily trained to detect GPT-2 output; it may be less reliable for GPT-4, Claude, or Gemini text.",
        "Short texts under 50 words produce unreliable results.",
        "Heavily edited AI-generated text may not be detected.",
        "Confidence scores are probabilistic indicators, not definitive proof.",
        "Text truncated to 512 tokens (approximately 350–400 words) for model compatibility.",
    ]


def _error(msg: str) -> Dict[str, Any]:
    return {"success": False, "error": msg}


def _model_unavailable(err: str) -> Dict[str, Any]:
    return {
        "success": False,
        "error": "Text detection model is not available.",
        "model_error": err,
        "result": "UNAVAILABLE",
        "limitations": _limitations(),
    }
