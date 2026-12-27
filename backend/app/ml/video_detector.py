"""
Video deepfake detection: extract frames with OpenCV, run image detector on a sample.
Aggregates per-frame results into a video-level verdict.
"""
import logging
import time
import os
from pathlib import Path
from typing import Dict, Any, List

from app.ml.image_detector import detect_image, ALLOWED_EXTENSIONS as IMG_EXT
from app.core.config import UPLOAD_DIR

logger = logging.getLogger(__name__)

VIDEO_EXTENSIONS = {".mp4", ".avi", ".mov", ".mkv", ".webm", ".flv"}
MAX_FRAMES = 16     # sample up to 16 frames
FRAME_INTERVAL = 1  # seconds between samples


def detect_video(file_path: str) -> Dict[str, Any]:
    path = Path(file_path)
    if path.suffix.lower() not in VIDEO_EXTENSIONS:
        return _error(f"Unsupported video format: {path.suffix}. Allowed: {', '.join(VIDEO_EXTENSIONS)}")

    file_size = path.stat().st_size
    if file_size > 200 * 1024 * 1024:
        return _error("File too large. Maximum video size is 200 MB.")

    try:
        import cv2
    except ImportError:
        return _error("OpenCV is not installed.")

    start = time.time()
    cap = cv2.VideoCapture(str(file_path))
    if not cap.isOpened():
        return _error("Could not open video file. It may be corrupted or encoded in an unsupported codec.")

    fps = cap.get(cv2.CAP_PROP_FPS) or 25
    total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
    duration = total_frames / fps if fps > 0 else 0
    width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
    height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))

    # Calculate which frame indices to sample
    sample_step = max(1, total_frames // MAX_FRAMES)
    frame_indices = list(range(0, total_frames, sample_step))[:MAX_FRAMES]

    frames_dir = UPLOAD_DIR / "images" / f"video_frames_{path.stem}"
    frames_dir.mkdir(parents=True, exist_ok=True)

    frame_results: List[Dict[str, Any]] = []
    sampled_paths: List[str] = []

    for idx in frame_indices:
        cap.set(cv2.CAP_PROP_POS_FRAMES, idx)
        ret, frame = cap.read()
        if not ret:
            continue
        frame_path = str(frames_dir / f"frame_{idx:06d}.jpg")
        cv2.imwrite(frame_path, frame)
        sampled_paths.append(frame_path)

    cap.release()

    if not sampled_paths:
        return _error("No frames could be extracted from the video.")

    # Face detection (optional, OpenCV Haar cascade)
    face_cascade = None
    try:
        cascade_path = cv2.data.haarcascades + "haarcascade_frontalface_default.xml"
        if os.path.exists(cascade_path):
            face_cascade = cv2.CascadeClassifier(cascade_path)
    except Exception:
        pass

    face_detected_count = 0
    for fp in sampled_paths:
        try:
            img = cv2.imread(fp)
            if img is not None and face_cascade is not None:
                gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
                faces = face_cascade.detectMultiScale(gray, 1.1, 4)
                if len(faces) > 0:
                    face_detected_count += 1
        except Exception:
            pass

    # Run image detector on each frame
    for fp in sampled_paths:
        result = detect_image(fp)
        frame_results.append({
            "frame_path": os.path.basename(fp),
            "frame_index": int(os.path.basename(fp).split("_")[1].split(".")[0]),
            "result": result.get("result", "UNKNOWN"),
            "confidence": result.get("confidence"),
            "success": result.get("success", False),
            "error": result.get("error"),
        })

    elapsed = time.time() - start

    # Aggregate results
    successful = [r for r in frame_results if r["success"] and r["result"] in ("REAL", "FAKE")]
    if not successful:
        return {
            "success": True,
            "result": "UNAVAILABLE",
            "confidence": None,
            "frames_analysed": len(frame_results),
            "frames_with_faces": face_detected_count,
            "face_detection_rate": round(face_detected_count / len(sampled_paths) * 100, 1) if sampled_paths else 0,
            "frame_results": frame_results,
            "processing_time": round(elapsed, 3),
            "video_metadata": {
                "duration_seconds": round(duration, 2),
                "fps": round(fps, 2),
                "resolution": f"{width}x{height}",
                "total_frames": total_frames,
            },
            "error": "Could not obtain predictions for any frame. The image detection model may not be loaded.",
            "limitations": _limitations(),
        }

    fake_frames = [r for r in successful if r["result"] == "FAKE"]
    fake_ratio = len(fake_frames) / len(successful)

    if fake_ratio >= 0.5:
        final_result = "FAKE"
    else:
        final_result = "REAL"

    avg_conf = sum(r["confidence"] for r in successful if r["confidence"] is not None) / len(successful)

    return {
        "success": True,
        "result": final_result,
        "confidence": round(avg_conf, 2),
        "fake_frame_ratio": round(fake_ratio * 100, 1),
        "frames_analysed": len(frame_results),
        "frames_successful": len(successful),
        "frames_fake": len(fake_frames),
        "frames_real": len(successful) - len(fake_frames),
        "frames_with_faces": face_detected_count,
        "face_detection_rate": round(face_detected_count / len(sampled_paths) * 100, 1) if sampled_paths else 0,
        "frame_results": frame_results,
        "processing_time": round(elapsed, 3),
        "video_metadata": {
            "duration_seconds": round(duration, 2),
            "fps": round(fps, 2),
            "resolution": f"{width}x{height}",
            "total_frames": total_frames,
        },
        "limitations": _limitations(),
    }


def _limitations():
    return [
        "Video analysis samples frames at regular intervals and may miss localised manipulation.",
        "The aggregate verdict is majority-vote across sampled frames.",
        "Face detection uses Haar cascade and may miss faces in low-light or unusual orientations.",
        "Audio track deepfakes are not analysed in the video module.",
    ]


def _error(msg: str) -> Dict[str, Any]:
    return {"success": False, "error": msg}
