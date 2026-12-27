import io
import pytest
from PIL import Image


def _make_png_bytes():
    img = Image.new("RGB", (64, 64), color=(128, 64, 32))
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return buf.getvalue()


def test_health(client):
    resp = client.get("/api/health")
    assert resp.status_code == 200
    assert resp.json()["status"] == "ok"


def test_text_detect_short(client, auth_headers):
    resp = client.post(
        "/api/detect/text",
        data={"text": "Short text"},
        headers=auth_headers,
    )
    assert resp.status_code == 200
    data = resp.json()
    # Short text should still return an analysis record
    assert "id" in data
    assert data["analysis_type"] == "text"


def test_text_detect_longer(client, auth_headers):
    long_text = (
        "Artificial intelligence has transformed many industries over the past decade. "
        "Machine learning models can now perform tasks that were previously thought to require human intelligence, "
        "such as image recognition, natural language processing, and strategic game playing. "
        "The rapid advancement of deep learning techniques has enabled these breakthroughs. "
        "However, questions remain about the ethical implications of deploying such systems at scale."
    )
    resp = client.post(
        "/api/detect/text",
        data={"text": long_text},
        headers=auth_headers,
    )
    assert resp.status_code == 200
    data = resp.json()
    assert data["analysis_type"] == "text"
    assert data["status"] in ("completed", "failed")


def test_image_detect_png(client, auth_headers):
    png_bytes = _make_png_bytes()
    resp = client.post(
        "/api/detect/image",
        files={"file": ("test.png", io.BytesIO(png_bytes), "image/png")},
        headers=auth_headers,
    )
    assert resp.status_code == 200
    data = resp.json()
    assert data["analysis_type"] == "image"
    assert data["status"] in ("completed", "failed")


def test_image_detect_wrong_type(client, auth_headers):
    resp = client.post(
        "/api/detect/image",
        files={"file": ("test.gif", io.BytesIO(b"GIF89a"), "image/gif")},
        headers=auth_headers,
    )
    assert resp.status_code == 400


def test_fact_check_empty(client, auth_headers):
    resp = client.post("/api/detect/fact-check", json={"claim": ""}, headers=auth_headers)
    assert resp.status_code == 200
    data = resp.json()
    assert data["status"] in ("failed", "completed")


def test_fact_check_valid(client, auth_headers):
    resp = client.post(
        "/api/detect/fact-check",
        json={"claim": "The Earth orbits the Sun."},
        headers=auth_headers,
    )
    assert resp.status_code == 200
    data = resp.json()
    assert data["analysis_type"] == "fact_check"


def test_analysis_list(client, auth_headers):
    resp = client.get("/api/analyses", headers=auth_headers)
    assert resp.status_code == 200
    data = resp.json()
    assert "items" in data
    assert "total" in data


def test_dashboard(client, auth_headers):
    resp = client.get("/api/analyses/dashboard", headers=auth_headers)
    assert resp.status_code == 200
    data = resp.json()
    assert "total_analyses" in data
    assert "type_breakdown" in data


def test_unauthenticated_detect(client):
    resp = client.post("/api/detect/fact-check", json={"claim": "Test claim."})
    assert resp.status_code == 403
