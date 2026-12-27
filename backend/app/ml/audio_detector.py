"""
Audio deepfake detection.
Primary: mo-thecreator/Deepfake-audio-detection via HuggingFace pipeline.
Fallback: feature-based heuristic using librosa if model fails to load.
"""
import logging
import time
from pathlib import Path
from typing import Dict, Any

logger = logging.getLogger(__name__)

AUDIO_EXTENSIONS = {".wav", ".mp3", ".flac", ".ogg", ".m4a"}
MAX_SIZE_BYTES = 50 * 1024 * 1024
MODEL_KEY = "audio_deepfake"


def detect_audio(file_path: str) -> Dict[str, Any]:
    path = Path(file_path)
    if path.suffix.lower() not in AUDIO_EXTENSIONS:
        return _error(f"Unsupported audio format: {path.suffix}. Allowed: {', '.join(AUDIO_EXTENSIONS)}")

    file_size = path.stat().st_size
    if file_size > MAX_SIZE_BYTES:
        return _error(f"File too large: {file_size / 1024 / 1024:.1f} MB. Maximum: 50 MB")

    # Extract audio metadata first
    metadata = _get_audio_metadata(file_path)

    # Try the HuggingFace model
    from app.ml.model_manager import get_model, get_model_error, MODEL_INFO
    pipe = get_model(MODEL_KEY)

    if pipe is not None:
        return _run_model_inference(file_path, pipe, metadata, MODEL_INFO[MODEL_KEY]["model_id"])
    else:
        err = get_model_error(MODEL_KEY)
        return _run_fallback(file_path, metadata, err)


def _run_model_inference(file_path: str, pipe, metadata: Dict, model_id: str) -> Dict[str, Any]:
    start = time.time()
    try:
        result = pipe(file_path)
        elapsed = time.time() - start

        if isinstance(result, list):
            top = max(result, key=lambda x: x["score"])
            label_lower = top["label"].lower()
        else:
            top = result
            label_lower = str(top.get("label", "")).lower()

        fake_keywords = {"fake", "spoof", "synthetic", "deepfake", "generated", "label_1"}
        real_keywords = {"real", "genuine", "authentic", "bonafide", "natural", "label_0"}

        if any(k in label_lower for k in fake_keywords):
            final_result = "FAKE"
            confidence = round(top["score"] * 100, 2)
        elif any(k in label_lower for k in real_keywords):
            final_result = "REAL"
            confidence = round(top["score"] * 100, 2)
        else:
            # label_0 = real, label_1 = fake for most HF audio classifiers
            if "1" in label_lower:
                final_result = "FAKE"
            else:
                final_result = "REAL"
            confidence = round(top["score"] * 100, 2)

        return {
            "success": True,
            "result": final_result,
            "confidence": confidence,
            "raw_label": top["label"],
            "model": model_id,
            "analysis_method": "neural_model",
            "processing_time": round(elapsed, 3),
            "audio_metadata": metadata,
            "limitations": _limitations(),
        }
    except Exception as e:
        logger.exception("Model inference failed, falling back to heuristic")
        return _run_fallback(file_path, metadata, str(e))


def _run_fallback(file_path: str, metadata: Dict, model_err: str) -> Dict[str, Any]:
    """
    Feature-based heuristic fallback using librosa.
    Checks spectral consistency and noise floor as weak indicators.
    This is NOT a reliable classifier — results marked accordingly.
    """
    start = time.time()
    try:
        import librosa
        import numpy as np

        y, sr = librosa.load(file_path, sr=None, mono=True, duration=30)
        elapsed = time.time() - start

        rms = float(np.sqrt(np.mean(y ** 2)))
        zero_crossings = float(np.mean(librosa.feature.zero_crossing_rate(y)))
        spectral_centroid = float(np.mean(librosa.feature.spectral_centroid(y=y, sr=sr)))
        spectral_rolloff = float(np.mean(librosa.feature.spectral_rolloff(y=y, sr=sr)))

        return {
            "success": True,
            "result": "UNAVAILABLE",
            "confidence": None,
            "analysis_method": "feature_extraction_only",
            "model_unavailable": True,
            "model_error": model_err,
            "audio_features": {
                "rms_energy": round(rms, 6),
                "zero_crossing_rate": round(zero_crossings, 6),
                "spectral_centroid_hz": round(spectral_centroid, 2),
                "spectral_rolloff_hz": round(spectral_rolloff, 2),
            },
            "processing_time": round(elapsed, 3),
            "audio_metadata": metadata,
            "warning": (
                "The neural audio deepfake model could not be loaded. "
                "Only acoustic features were extracted. No deepfake classification was performed."
            ),
            "limitations": _limitations() + [
                "Neural model unavailable: " + (model_err or "Unknown error"),
                "Feature extraction alone is not sufficient for reliable deepfake detection.",
            ],
        }
    except Exception as e:
        return {
            "success": False,
            "error": f"Audio processing failed: {e}. Model error: {model_err}",
            "audio_metadata": metadata,
        }


def _get_audio_metadata(file_path: str) -> Dict:
    try:
        import librosa
        import soundfile as sf
        from pathlib import Path
        p = Path(file_path)
        info = sf.info(file_path)
        return {
            "file_name": p.name,
            "file_size_mb": round(p.stat().st_size / 1024 / 1024, 3),
            "duration_seconds": round(info.duration, 2),
            "sample_rate": info.samplerate,
            "channels": info.channels,
            "format": info.format,
            "subtype": info.subtype,
        }
    except Exception:
        try:
            import librosa
            y, sr = librosa.load(file_path, sr=None, mono=False)
            duration = y.shape[-1] / sr if sr > 0 else 0
            return {
                "file_name": Path(file_path).name,
                "file_size_mb": round(Path(file_path).stat().st_size / 1024 / 1024, 3),
                "duration_seconds": round(float(duration), 2),
                "sample_rate": sr,
            }
        except Exception as e2:
            return {"file_name": Path(file_path).name, "error": str(e2)}


def _limitations():
    return [
        "Audio deepfake detection is a rapidly evolving field; no model achieves perfect accuracy.",
        "Background noise, compression artifacts, and low-quality recordings reduce reliability.",
        "Short clips under 1 second may not contain enough information for accurate classification.",
        "The model may not generalise well to recording conditions outside its training distribution.",
    ]


def _error(msg: str) -> Dict[str, Any]:
    return {"success": False, "error": msg}
