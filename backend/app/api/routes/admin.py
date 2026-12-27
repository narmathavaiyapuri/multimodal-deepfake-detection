from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from sqlalchemy import func, desc
from typing import List

from app.db.database import get_db
from app.models.user import User
from app.models.analysis import Analysis
from app.schemas.user import UserOut
from app.core.security import get_current_admin

router = APIRouter(prefix="/admin", tags=["Admin"])


@router.get("/users", response_model=List[UserOut])
def list_users(
    db: Session = Depends(get_db),
    _: User = Depends(get_current_admin),
):
    return db.query(User).order_by(desc(User.created_at)).all()


@router.get("/stats")
def admin_stats(
    db: Session = Depends(get_db),
    _: User = Depends(get_current_admin),
):
    total_users = db.query(User).count()
    total_analyses = db.query(Analysis).count()

    type_rows = db.query(Analysis.analysis_type, func.count()).group_by(Analysis.analysis_type).all()
    result_rows = db.query(Analysis.result, func.count()).filter(Analysis.result.isnot(None)).group_by(Analysis.result).all()

    return {
        "total_users": total_users,
        "total_analyses": total_analyses,
        "analyses_by_type": {r[0]: r[1] for r in type_rows},
        "analyses_by_result": {r[0]: r[1] for r in result_rows},
    }


@router.patch("/users/{user_id}/toggle-active")
def toggle_user_active(
    user_id: int,
    db: Session = Depends(get_db),
    _: User = Depends(get_current_admin),
):
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(404, "User not found")
    user.is_active = not user.is_active
    db.commit()
    return {"id": user.id, "is_active": user.is_active}


@router.patch("/users/{user_id}/toggle-admin")
def toggle_user_admin(
    user_id: int,
    db: Session = Depends(get_db),
    current_admin: User = Depends(get_current_admin),
):
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(404, "User not found")
    if user.id == current_admin.id:
        raise HTTPException(400, "Cannot modify your own admin status")
    user.is_admin = not user.is_admin
    db.commit()
    return {"id": user.id, "is_admin": user.is_admin}
