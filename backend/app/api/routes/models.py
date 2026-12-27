from fastapi import APIRouter, Depends
from app.ml.model_manager import get_model_status, MODEL_INFO
from app.core.security import get_current_user

router = APIRouter(prefix="/models", tags=["Models"])


@router.get("/status")
def model_status(_=Depends(get_current_user)):
    status = get_model_status()
    result = {}
    for key, info in MODEL_INFO.items():
        result[key] = {
            **status.get(key, {"loaded": False, "error": None}),
            "model_id": info["model_id"],
            "description": info["description"],
        }
    return result
