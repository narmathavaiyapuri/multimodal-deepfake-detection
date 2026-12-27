import pytest
from pathlib import Path


@pytest.fixture(scope="module", autouse=True)
def seed_analyses(client, auth_headers):
    # Create a couple of analyses so report tests have data
    client.post(
        "/api/detect/text",
        data={"text": "This is a sufficiently long sample text used as analysis seed data for report testing. It contains many words so the detector path is exercised."},
        headers=auth_headers,
    )
    client.post("/api/detect/fact-check", json={"claim": "Sample claim for report tests."}, headers=auth_headers)


def _first_analysis_id(client, auth_headers):
    resp = client.get("/api/analyses", headers=auth_headers)
    assert resp.status_code == 200
    items = resp.json()["items"]
    assert items, "Expected at least one analysis created by earlier tests"
    return items[0]["id"]


def test_generate_report(client, auth_headers):
    analysis_id = _first_analysis_id(client, auth_headers)
    resp = client.post(f"/api/analyses/{analysis_id}/report", headers=auth_headers)
    assert resp.status_code == 201
    report = resp.json()
    assert report["analysis_id"] == analysis_id
    assert report["file_name"].endswith(".pdf")

    # Verify PDF file exists and has a PDF header
    report_id = report["id"]
    dl = client.get(
        f"/api/analyses/{analysis_id}/report/{report_id}/download",
        headers=auth_headers,
    )
    assert dl.status_code == 200
    assert dl.headers["content-type"] == "application/pdf"
    assert dl.content[:4] == b"%PDF"


def test_report_for_missing_analysis(client, auth_headers):
    resp = client.post("/api/analyses/999999/report", headers=auth_headers)
    assert resp.status_code == 404


def test_get_analysis_detail(client, auth_headers):
    analysis_id = _first_analysis_id(client, auth_headers)
    resp = client.get(f"/api/analyses/{analysis_id}", headers=auth_headers)
    assert resp.status_code == 200
    assert resp.json()["id"] == analysis_id


def test_delete_analysis(client, auth_headers):
    # Create a fresh text analysis then delete it
    resp = client.post(
        "/api/detect/text",
        data={"text": "Another sample text for deletion testing purposes with enough words to count properly here."},
        headers=auth_headers,
    )
    assert resp.status_code == 200
    aid = resp.json()["id"]
    resp = client.delete(f"/api/analyses/{aid}", headers=auth_headers)
    assert resp.status_code == 204
    resp = client.get(f"/api/analyses/{aid}", headers=auth_headers)
    assert resp.status_code == 404


def test_admin_endpoints_forbidden_for_normal_user(client, auth_headers):
    resp = client.get("/api/admin/users", headers=auth_headers)
    assert resp.status_code == 403
