import os
import time
import shutil
import uuid
from pathlib import Path
from typing import Optional

from fastapi import APIRouter, Depends, File, UploadFile, HTTPException, Form, BackgroundTasks
from sqlalchemy.orm import Session

from app.db.database import get_db
from app.models.user import User
from app.models.analysis import Analysis, AnalysisEvidence
from app.schemas.analysis import AnalysisOut, FactCheckRequest, TextDetectRequest
from app.core.security import get_current_user
from app.core.config import UPLOAD_DIR

router = APIRouter(prefix="/detect", tags=["Detection"])

MAX_FILE_MB = 50
IMAGE_EXT = {".jpg", ".jpeg", ".png", ".webp"}
VIDEO_EXT = {".mp4", ".avi", ".mov", ".mkv", ".webm", ".flv"}
AUDIO_EXT = {".wav", ".mp3", ".flac", ".ogg", ".m4a"}
TEXT_EXT = {".txt", ".md"}


def _save_upload(file: UploadFile, subfolder: str) -> tuple[str, str, int, str]:
    dest_dir = UPLOAD_DIR / subfolder
    dest_dir.mkdir(parents=True, exist_ok=True)
    suffix = Path(file.filename).suffix.lower()
    unique_name = f"{uuid.uuid4().hex}{suffix}"
    dest_path = dest_dir / unique_name
    total = 0
    with open(dest_path, "wb") as f:
        while chunk := file.file.read(1024 * 1024):
            total += len(chunk)
            if total > MAX_FILE_MB * 1024 * 1024:
                dest_path.unlink(missing_ok=True)
                raise HTTPException(413, f"File exceeds {MAX_FILE_MB} MB limit")
            f.write(chunk)
    return str(dest_path), unique_name, total, suffix


def _save_analysis(db, user_id, analysis_type, **kwargs) -> Analysis:
    a = Analysis(user_id=user_id, analysis_type=analysis_type, status="processing", **kwargs)
    db.add(a)
    db.commit()
    db.refresh(a)
    return a


def _finish_analysis(db, analysis: Analysis, result_data: dict):
    if not result_data.get("success", False):
        analysis.status = "failed"
        analysis.error_message = result_data.get("error", "Unknown error")
    else:
        analysis.status = "completed"
        analysis.result = result_data.get("result")
        analysis.confidence = result_data.get("confidence")
        analysis.model_used = result_data.get("model")
        analysis.processing_time = result_data.get("processing_time")

        # Store extra fields in extra_data
        extra_keys = [
            "ai_probability", "human_probability", "word_count", "char_count",
            "all_scores", "image_size", "frame_results", "frames_analysed",
            "frames_fake", "frames_real", "fake_frame_ratio", "video_metadata",
            "audio_features", "audio_metadata", "analysis_method",
            "model_unavailable", "warning", "explanation",
        ]
        extra = {k: result_data[k] for k in extra_keys if k in result_data}
        if result_data.get("limitations"):
            extra["limitations"] = result_data["limitations"]
        analysis.extra_data = extra

    db.commit()
    db.refresh(analysis)
    return analysis


# ── Image ──────────────────────────────────────────────────────────────────
@router.post("/image", response_model=AnalysisOut)
async def detect_image_endpoint(
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    suffix = Path(file.filename).suffix.lower()
    if suffix not in IMAGE_EXT:
        raise HTTPException(400, f"Unsupported image type: {suffix}. Allowed: {', '.join(IMAGE_EXT)}")

    file_path, unique_name, file_size, _ = _save_upload(file, "images")
    analysis = _save_analysis(
        db, current_user.id, "image",
        file_path=file_path, file_name=file.filename,
        file_size=file_size, file_type=suffix,
    )
    try:
        from app.ml.image_detector import detect_image
        result_data = detect_image(file_path)
    except Exception as e:
        result_data = {"success": False, "error": str(e)}

    return _finish_analysis(db, analysis, result_data)


# ── Video ──────────────────────────────────────────────────────────────────
@router.post("/video", response_model=AnalysisOut)
async def detect_video_endpoint(
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    suffix = Path(file.filename).suffix.lower()
    if suffix not in VIDEO_EXT:
        raise HTTPException(400, f"Unsupported video type: {suffix}. Allowed: {', '.join(VIDEO_EXT)}")

    file_path, unique_name, file_size, _ = _save_upload(file, "videos")
    analysis = _save_analysis(
        db, current_user.id, "video",
        file_path=file_path, file_name=file.filename,
        file_size=file_size, file_type=suffix,
    )
    try:
        from app.ml.video_detector import detect_video
        result_data = detect_video(file_path)
    except Exception as e:
        result_data = {"success": False, "error": str(e)}

    return _finish_analysis(db, analysis, result_data)


# ── Text ───────────────────────────────────────────────────────────────────
@router.post("/text", response_model=AnalysisOut)
async def detect_text_endpoint(
    text: Optional[str] = Form(None),
    file: Optional[UploadFile] = File(None),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    input_text = ""
    if file is not None:
        suffix = Path(file.filename).suffix.lower()
        if suffix not in TEXT_EXT:
            raise HTTPException(400, f"Unsupported text file type: {suffix}. Allowed: {', '.join(TEXT_EXT)}")
        content = await file.read()
        try:
            input_text = content.decode("utf-8")
        except Exception:
            raise HTTPException(400, "Could not decode text file as UTF-8")
    elif text:
        input_text = text
    else:
        raise HTTPException(400, "Provide either a text string or a text file")

    input_text = input_text[:10000]
    analysis = _save_analysis(
        db, current_user.id, "text",
        input_text=input_text[:500],
    )
    try:
        from app.ml.text_detector import detect_text
        result_data = detect_text(input_text)
    except Exception as e:
        result_data = {"success": False, "error": str(e)}

    return _finish_analysis(db, analysis, result_data)


# ── Audio ──────────────────────────────────────────────────────────────────
@router.post("/audio", response_model=AnalysisOut)
async def detect_audio_endpoint(
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    suffix = Path(file.filename).suffix.lower()
    if suffix not in AUDIO_EXT:
        raise HTTPException(400, f"Unsupported audio type: {suffix}. Allowed: {', '.join(AUDIO_EXT)}")

    file_path, unique_name, file_size, _ = _save_upload(file, "audio")
    analysis = _save_analysis(
        db, current_user.id, "audio",
        file_path=file_path, file_name=file.filename,
        file_size=file_size, file_type=suffix,
    )
    try:
        from app.ml.audio_detector import detect_audio
        result_data = detect_audio(file_path)
    except Exception as e:
        result_data = {"success": False, "error": str(e)}

    return _finish_analysis(db, analysis, result_data)


# ── Fact Check ─────────────────────────────────────────────────────────────
@router.post("/fact-check", response_model=AnalysisOut)
async def fact_check_endpoint(
    payload: FactCheckRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    analysis = _save_analysis(
        db, current_user.id, "fact_check",
        input_text=payload.claim[:1000],
    )
    try:
        from app.ml.fact_checker import verify_claim
        result_data = verify_claim(payload.claim)
    except Exception as e:
        result_data = {"success": False, "error": str(e)}

    # Persist evidence records
    if result_data.get("success") and result_data.get("evidence"):
        for ev in result_data["evidence"]:
            evidence_record = AnalysisEvidence(
                analysis_id=analysis.id,
                title=ev.get("title"),
                url=ev.get("url"),
                source=ev.get("source"),
                snippet=ev.get("snippet"),
                similarity_score=ev.get("similarity_score"),
                stance=ev.get("stance"),
            )
            db.add(evidence_record)
        db.commit()

    return _finish_analysis(db, analysis, result_data)
