import os
os.environ["TESTING"] = "1"
# Point the app settings at the test SQLite DB before any app imports
os.environ["DATABASE_URL"] = "sqlite://"

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

# App imports AFTER env vars are set
from app.main import app
from app.db.database import Base, get_db

SQLALCHEMY_TEST_URL = "sqlite://"

engine = create_engine(
    SQLALCHEMY_TEST_URL,
    connect_args={"check_same_thread": False},
    poolclass=StaticPool,
)
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


def override_get_db():
    db = TestingSessionLocal()
    try:
        yield db
    finally:
        db.close()


app.dependency_overrides[get_db] = override_get_db


@pytest.fixture(scope="module")
def client():
    Base.metadata.create_all(bind=engine)
    with TestClient(app) as c:
        yield c
    Base.metadata.drop_all(bind=engine)


@pytest.fixture(scope="module")
def test_user(client):
    response = client.post("/api/auth/register", json={
        "email": "test@example.com",
        "full_name": "Test User",
        "password": "TestPass123!",
    })
    assert response.status_code == 201
    return response.json()


@pytest.fixture(scope="module")
def auth_headers(test_user):
    return {"Authorization": f"Bearer {test_user['access_token']}"}


# ── Mock the ML layer so tests do not download models ──────────────────────
import sys
import types

mock_ml = types.ModuleType("app.ml.mocked")

def _fake_image_result(path):
    return {"success": True, "result": "REAL", "confidence": 87.5,
            "model": "mock-image-model", "processing_time": 0.01,
            "limitations": ["mocked for testing"]}

def _fake_video_result(path):
    return {"success": True, "result": "FAKE", "confidence": 61.2,
            "model": "mock-video-model", "processing_time": 0.01,
            "frames_analysed": 4, "limitations": ["mocked for testing"]}

def _fake_text_result(text):
    return {"success": True, "result": "HUMAN_WRITTEN", "confidence": 72.1,
            "ai_probability": 27.9, "human_probability": 72.1,
            "model": "mock-text-model", "processing_time": 0.01,
            "word_count": len(text.split()), "limitations": ["mocked for testing"]}

def _fake_audio_result(path):
    return {"success": True, "result": "REAL", "confidence": 80.0,
            "model": "mock-audio-model", "processing_time": 0.01,
            "audio_metadata": {"file_name": "x.wav"},
            "limitations": ["mocked for testing"]}

def _fake_fact_result(claim):
    return {"success": True, "result": "UNVERIFIED", "confidence": None,
            "explanation": "mocked", "evidence": [], "processing_time": 0.01,
            "limitations": ["mocked for testing"]}

import app.ml.image_detector as _img
_img.detect_image = _fake_image_result
import app.ml.video_detector as _vid
_vid.detect_video = _fake_video_result
import app.ml.text_detector as _txt
_txt.detect_text = _fake_text_result
import app.ml.audio_detector as _aud
_aud.detect_audio = _fake_audio_result
import app.ml.fact_checker as _fc
_fc._original_verify_claim = _fc.verify_claim  # preserved for unit tests
_fc.verify_claim = _fake_fact_result

# The detection routes import lazily inside handlers via `from app.ml.X import fn`,
# which resolves at call time — patching module attributes above covers that.
