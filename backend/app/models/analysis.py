from sqlalchemy import (
    Column, Integer, String, Boolean, DateTime,
    Float, Text, ForeignKey, JSON, func
)
from sqlalchemy.orm import relationship
from app.db.database import Base


class Analysis(Base):
    __tablename__ = "analyses"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    analysis_type = Column(String, nullable=False)  # image, video, text, audio, fact_check
    status = Column(String, default="pending")       # pending, processing, completed, failed
    result = Column(String, nullable=True)           # REAL, FAKE, AI_GENERATED, HUMAN_WRITTEN, SUPPORTED, CONTRADICTED, UNVERIFIED
    confidence = Column(Float, nullable=True)
    input_text = Column(Text, nullable=True)
    file_path = Column(String, nullable=True)
    file_name = Column(String, nullable=True)
    file_size = Column(Integer, nullable=True)
    file_type = Column(String, nullable=True)
    model_used = Column(String, nullable=True)
    processing_time = Column(Float, nullable=True)
    extra_data = Column(JSON, nullable=True)
    error_message = Column(Text, nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())

    user = relationship("User", backref="analyses")
    evidence = relationship("AnalysisEvidence", back_populates="analysis", cascade="all, delete-orphan")
    reports = relationship("Report", back_populates="analysis", cascade="all, delete-orphan")


class AnalysisEvidence(Base):
    __tablename__ = "analysis_evidence"

    id = Column(Integer, primary_key=True, index=True)
    analysis_id = Column(Integer, ForeignKey("analyses.id"), nullable=False, index=True)
    title = Column(String, nullable=True)
    url = Column(String, nullable=True)
    source = Column(String, nullable=True)
    snippet = Column(Text, nullable=True)
    similarity_score = Column(Float, nullable=True)
    stance = Column(String, nullable=True)  # supports, contradicts, neutral
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    analysis = relationship("Analysis", back_populates="evidence")


class Report(Base):
    __tablename__ = "reports"

    id = Column(Integer, primary_key=True, index=True)
    analysis_id = Column(Integer, ForeignKey("analyses.id"), nullable=False, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    file_path = Column(String, nullable=False)
    file_name = Column(String, nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    analysis = relationship("Analysis", back_populates="reports")
    user = relationship("User", backref="reports")
