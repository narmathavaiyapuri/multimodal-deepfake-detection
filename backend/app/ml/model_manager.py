"""
Lazy-loading model manager. Models are loaded on first use and cached in memory.
Only one heavy model is loaded at a time to stay within 16 GB RAM.
"""
import logging
from typing import Optional, Dict, Any
from pathlib import Path

from app.core.config import MODELS_CACHE_DIR

logger = logging.getLogger(__name__)

_model_registry: Dict[str, Any] = {}
_model_errors: Dict[str, str] = {}

MODEL_INFO = {
    "image_deepfake": {
        "model_id": "dima806/deepfake_vs_real_image_detection",
        "task": "image-classification",
        "description": "ViT-based image deepfake detection fine-tuned on CIFAKE dataset",
    },
    "text_detector": {
        "model_id": "openai-community/roberta-base-openai-detector",
        "task": "text-classification",
        "description": "RoBERTa fine-tuned by OpenAI to detect GPT-2 generated text",
    },
    "audio_deepfake": {
        "model_id": "mo-thecreator/Deepfake-audio-detection",
        "task": "audio-classification",
        "description": "Audio deepfake detection model",
    },
    "nli": {
        "model_id": "cross-encoder/nli-deberta-v3-small",
        "task": "text-classification",
        "description": "NLI model for fact-checking stance classification",
    },
    "embeddings": {
        "model_id": "sentence-transformers/all-MiniLM-L6-v2",
        "task": "feature-extraction",
        "description": "Sentence embedding model for semantic similarity",
    },
}


def get_model(model_key: str) -> Optional[Any]:
    if model_key in _model_registry:
        return _model_registry[model_key]
    if model_key in _model_errors:
        return None
    try:
        _load_model(model_key)
        return _model_registry.get(model_key)
    except Exception as e:
        _model_errors[model_key] = str(e)
        logger.error(f"Failed to load model {model_key}: {e}")
        return None


def _load_model(model_key: str):
    info = MODEL_INFO.get(model_key)
    if not info:
        raise ValueError(f"Unknown model key: {model_key}")

    logger.info(f"Loading model: {info['model_id']}")

    if model_key == "image_deepfake":
        from transformers import pipeline
        pipe = pipeline(
            "image-classification",
            model=info["model_id"],
            device=-1,  # CPU
        )
        _model_registry[model_key] = pipe

    elif model_key == "text_detector":
        from transformers import pipeline
        pipe = pipeline(
            "text-classification",
            model=info["model_id"],
            device=-1,
        )
        _model_registry[model_key] = pipe

    elif model_key == "audio_deepfake":
        from transformers import pipeline
        try:
            pipe = pipeline(
                "audio-classification",
                model=info["model_id"],
                device=-1,
            )
            _model_registry[model_key] = pipe
        except Exception as e:
            raise RuntimeError(
                f"Audio deepfake model failed to load: {e}. "
                "This model may require specific dependencies or architecture support."
            )

    elif model_key == "nli":
        from sentence_transformers import CrossEncoder
        # use_fast=False avoids a tokenizer.json parsing bug with this
        # checkpoint under transformers 4.35; the slow tokenizer works fine.
        # max_length is set explicitly so premise/hypothesis pairs are
        # tokenized deterministically; the caller additionally pre-truncates
        # the premise so the hypothesis (the claim) always survives.
        model = CrossEncoder(
            info["model_id"],
            tokenizer_args={"use_fast": False},
            max_length=384,
        )
        _model_registry[model_key] = model

    elif model_key == "embeddings":
        from sentence_transformers import SentenceTransformer
        model = SentenceTransformer(
            info["model_id"],
            cache_folder=str(MODELS_CACHE_DIR),
        )
        _model_registry[model_key] = model
    logger.info(f"Model {model_key} loaded successfully.")


def get_model_error(model_key: str) -> Optional[str]:
    return _model_errors.get(model_key)


# Canonical fallback order for three-way NLI CrossEncoders when the
# checkpoint does not expose id2label: [contradiction, entailment, neutral].
NLI_FALLBACK_LABEL_ORDER = ["contradiction", "entailment", "neutral"]


def resolve_nli_label_map(id2label: Optional[Dict[Any, str]]) -> Dict[str, int]:
    """Derive {stance: score_index} from a checkpoint's id2label mapping.

    Returns keys 'contradiction', 'entailment', 'neutral' mapped to the score
    index each label occupies. Falls back to the canonical order when the
    mapping is missing or incomplete, and never guesses silently: unknown
    labels are ignored and missing stances take the fallback positions.
    """
    resolved: Dict[str, int] = {}
    if id2label:
        for idx, label in id2label.items():
            try:
                idx_int = int(idx)
            except (TypeError, ValueError):
                continue
            l = str(label).lower()
            if "contradict" in l:
                resolved["contradiction"] = idx_int
            elif "entail" in l:
                resolved["entailment"] = idx_int
            elif "neutral" in l:
                resolved["neutral"] = idx_int
    for fallback_pos, stance in enumerate(NLI_FALLBACK_LABEL_ORDER):
        resolved.setdefault(stance, fallback_pos)
    return resolved


def get_nli_label_map() -> Dict[str, int]:
    """Label map for the currently loaded NLI CrossEncoder (or the canonical
    fallback when the model/config is unavailable)."""
    model = _model_registry.get("nli")
    id2label = None
    try:
        id2label = model.model.config.id2label  # type: ignore[attr-defined]
    except Exception:
        id2label = None
    return resolve_nli_label_map(id2label)


def get_model_status() -> Dict[str, Any]:
    status = {}
    for key in MODEL_INFO:
        if key in _model_registry:
            status[key] = {"loaded": True, "error": None}
        elif key in _model_errors:
            status[key] = {"loaded": False, "error": _model_errors[key]}
        else:
            status[key] = {"loaded": False, "error": None}
    return status
