"""FastAPI endpoint integration tests using TestClient."""

from __future__ import annotations

from unittest.mock import patch

from fastapi.testclient import TestClient

from main import app
from pipeline.pipeline import build_analysis_response
from tests.conftest import make_image_bytes

client = TestClient(app)


def test_health_endpoint():
    resp = client.get("/api/health")
    assert resp.status_code == 200
    body = resp.json()
    assert body["status"] == "ok"
    assert "ai_configured" in body


def test_analyze_rejects_corrupted_upload():
    resp = client.post(
        "/api/analyze",
        files={"file": ("bad.jpg", b"not-an-image", "image/jpeg")},
    )
    assert resp.status_code == 400
    assert resp.json()["detail"]["error_code"] == "INVALID_IMAGE"


def test_analyze_success_with_mocked_pipeline(sample_label):
    mock_result = build_analysis_response(sample_label)
    with patch("routes.analyze.run_pipeline", return_value=mock_result):
        resp = client.post(
            "/api/analyze",
            files={"file": ("label.png", make_image_bytes("PNG"), "image/png")},
        )
    assert resp.status_code == 200
    data = resp.json()
    assert data["product_name"] == "Whole Grain Oat Biscuits"
    assert data["nutrition_score"]["is_available"] is True
    assert len(data["ingredient_assessments"]) == 7


def test_analyze_rejects_second_image_instead_of_ignoring_it():
    with patch("routes.analyze.run_pipeline") as run_pipeline:
        resp = client.post(
            "/api/analyze",
            files=[
                ("file", ("label.png", make_image_bytes("PNG"), "image/png")),
                (
                    "ingredients_file",
                    ("ingredients.png", make_image_bytes("PNG"), "image/png"),
                ),
            ],
        )

    assert resp.status_code == 422
    assert resp.json()["detail"]["error_code"] == "MULTIPLE_IMAGES_NOT_SUPPORTED"
    run_pipeline.assert_not_called()


def test_recalculate_endpoint_updates_without_ai(sample_label):
    payload = sample_label.model_dump()
    payload["product_name"] = "Updated Oat Biscuits"
    resp = client.post("/api/recalculate", json=payload)
    assert resp.status_code == 200
    data = resp.json()
    assert data["product_name"] == "Updated Oat Biscuits"
    assert data["token_usage"]["input_tokens"] == 0
