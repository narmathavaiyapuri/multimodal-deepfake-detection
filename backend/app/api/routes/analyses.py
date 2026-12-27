import math
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session
from sqlalchemy import func, desc

from app.db.database import get_db
from app.models.user import User
from app.models.analysis import Analysis, Report
from app.schemas.analysis import AnalysisOut, AnalysisList, ReportOut, DashboardStats
from app.core.security import get_current_user, get_current_admin

router = APIRouter(prefix="/analyses", tags=["Analyses"])


@router.get("", response_model=AnalysisList)
def list_analyses(
    page: int = Query(1, ge=1),
    size: int = Query(20, ge=1, le=100),
    analysis_type: Optional[str] = Query(None),
    result: Optional[str] = Query(None),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    query = db.query(Analysis).filter(Analysis.user_id == current_user.id)
    if analysis_type:
        query = query.filter(Analysis.analysis_type == analysis_type)
    if result:
        query = query.filter(Analysis.result == result)
    total = query.count()
    items = query.order_by(desc(Analysis.created_at)).offset((page - 1) * size).limit(size).all()
    return AnalysisList(
        items=items, total=total, page=page, size=size,
        pages=math.ceil(total / size) if total else 1,
    )


@router.get("/dashboard", response_model=DashboardStats)
def dashboard_stats(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    q = db.query(Analysis).filter(Analysis.user_id == current_user.id)
    total = q.count()

    deepfake = q.filter(Analysis.result.in_(["FAKE"])).count()
    ai_text = q.filter(Analysis.result == "AI_GENERATED").count()
    supported = q.filter(Analysis.result == "SUPPORTED").count()
    contradicted = q.filter(Analysis.result == "CONTRADICTED").count()
    unverified = q.filter(Analysis.result == "UNVERIFIED").count()
    real = q.filter(Analysis.result.in_(["REAL", "HUMAN_WRITTEN"])).count()

    # Type breakdown
    type_rows = db.query(Analysis.analysis_type, func.count()).filter(
        Analysis.user_id == current_user.id
    ).group_by(Analysis.analysis_type).all()
    type_breakdown = {r[0]: r[1] for r in type_rows}

    # Result breakdown
    result_rows = db.query(Analysis.result, func.count()).filter(
        Analysis.user_id == current_user.id,
        Analysis.result.isnot(None),
    ).group_by(Analysis.result).all()
    result_breakdown = {r[0]: r[1] for r in result_rows}

    recent = q.order_by(desc(Analysis.created_at)).limit(10).all()

    return DashboardStats(
        total_analyses=total,
        deepfake_detections=deepfake,
        ai_text_detections=ai_text,
        supported_claims=supported,
        contradicted_claims=contradicted,
        unverified_claims=unverified,
        real_detections=real,
        type_breakdown=type_breakdown,
        result_breakdown=result_breakdown,
        recent_analyses=recent,
    )


@router.get("/{analysis_id}", response_model=AnalysisOut)
def get_analysis(
    analysis_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    analysis = db.query(Analysis).filter(
        Analysis.id == analysis_id,
        Analysis.user_id == current_user.id,
    ).first()
    if not analysis:
        raise HTTPException(404, "Analysis not found")
    return analysis


@router.delete("/{analysis_id}", status_code=204)
def delete_analysis(
    analysis_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    analysis = db.query(Analysis).filter(
        Analysis.id == analysis_id,
        Analysis.user_id == current_user.id,
    ).first()
    if not analysis:
        raise HTTPException(404, "Analysis not found")
    db.delete(analysis)
    db.commit()


# ── Reports ────────────────────────────────────────────────────────────────
@router.post("/{analysis_id}/report", response_model=ReportOut, status_code=201)
def generate_report(
    analysis_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    analysis = db.query(Analysis).filter(
        Analysis.id == analysis_id,
        Analysis.user_id == current_user.id,
    ).first()
    if not analysis:
        raise HTTPException(404, "Analysis not found")
    if analysis.status != "completed":
        raise HTTPException(400, "Cannot generate report for an incomplete analysis")

    from app.services.report_service import generate_report as gen_pdf
    from pathlib import Path

    analysis_dict = {
        "id": analysis.id,
        "analysis_type": analysis.analysis_type,
        "status": analysis.status,
        "result": analysis.result,
        "confidence": analysis.confidence,
        "input_text": analysis.input_text,
        "file_name": analysis.file_name,
        "file_size": analysis.file_size,
        "file_type": analysis.file_type,
        "model_used": analysis.model_used,
        "processing_time": analysis.processing_time,
        "extra_data": analysis.extra_data or {},
        "created_at": analysis.created_at,
        "evidence": [
            {
                "title": e.title, "url": e.url, "source": e.source,
                "snippet": e.snippet, "similarity_score": e.similarity_score,
                "stance": e.stance,
            }
            for e in (analysis.evidence or [])
        ],
    }
    user_dict = {
        "full_name": current_user.full_name,
        "email": current_user.email,
    }

    file_path = gen_pdf(analysis_dict, user_dict)
    file_name = Path(file_path).name

    report = Report(
        analysis_id=analysis.id,
        user_id=current_user.id,
        file_path=file_path,
        file_name=file_name,
    )
    db.add(report)
    db.commit()
    db.refresh(report)
    return report


@router.get("/{analysis_id}/report/{report_id}/download")
def download_report(
    analysis_id: int,
    report_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    report = db.query(Report).filter(
        Report.id == report_id,
        Report.user_id == current_user.id,
        Report.analysis_id == analysis_id,
    ).first()
    if not report:
        raise HTTPException(404, "Report not found")
    from pathlib import Path
    if not Path(report.file_path).exists():
        raise HTTPException(404, "Report file not found on disk")
    return FileResponse(
        path=report.file_path,
        filename=report.file_name,
        media_type="application/pdf",
    )


@router.get("/{analysis_id}/reports", response_model=list[ReportOut])
def list_reports(
    analysis_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    analysis = db.query(Analysis).filter(
        Analysis.id == analysis_id,
        Analysis.user_id == current_user.id,
    ).first()
    if not analysis:
        raise HTTPException(404, "Analysis not found")
    return analysis.reports
