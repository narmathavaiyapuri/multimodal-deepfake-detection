from pydantic import BaseModel
from typing import Optional, List, Any, Dict
from datetime import datetime


class EvidenceOut(BaseModel):
    id: int
    title: Optional[str] = None
    url: Optional[str] = None
    source: Optional[str] = None
    snippet: Optional[str] = None
    similarity_score: Optional[float] = None
    stance: Optional[str] = None

    class Config:
        from_attributes = True


class AnalysisOut(BaseModel):
    id: int
    user_id: int
    analysis_type: str
    status: str
    result: Optional[str] = None
    confidence: Optional[float] = None
    input_text: Optional[str] = None
    file_name: Optional[str] = None
    file_size: Optional[int] = None
    file_type: Optional[str] = None
    model_used: Optional[str] = None
    processing_time: Optional[float] = None
    extra_data: Optional[Dict[str, Any]] = None
    error_message: Optional[str] = None
    created_at: datetime
    evidence: List[EvidenceOut] = []

    class Config:
        from_attributes = True


class AnalysisList(BaseModel):
    items: List[AnalysisOut]
    total: int
    page: int
    size: int
    pages: int


class FactCheckRequest(BaseModel):
    claim: str


class TextDetectRequest(BaseModel):
    text: str


class ReportOut(BaseModel):
    id: int
    analysis_id: int
    file_name: str
    created_at: datetime

    class Config:
        from_attributes = True


class DashboardStats(BaseModel):
    total_analyses: int
    deepfake_detections: int
    ai_text_detections: int
    supported_claims: int
    contradicted_claims: int
    unverified_claims: int
    real_detections: int
    type_breakdown: Dict[str, int]
    result_breakdown: Dict[str, int]
    recent_analyses: List[AnalysisOut]
