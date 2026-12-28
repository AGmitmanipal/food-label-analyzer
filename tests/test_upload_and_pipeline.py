"""Tests for Anthropic Files API upload, cleanup, and mocked pipeline runs."""

from __future__ import annotations

from types import SimpleNamespace
from unittest.mock import MagicMock

import io
import pytest

from pipeline.file_upload import delete_file, upload_validated_image
from pipeline.image_validator import validate_image_bytes
from pipeline.label_extractor import ExtractionError, extract_label
from pipeline.pipeline import run_pipeline
from tests.conftest import make_image_bytes


def test_upload_and_delete_file_with_mock_client():
    mock_client = MagicMock()
    mock_client.files.upload.return_value = SimpleNamespace(id="file_test_123")
    mock_client.files.delete.return_value = SimpleNamespace(id="file_test_123", deleted=True)

    img = validate_image_bytes(make_image_bytes("PNG"), content_type="image/png", filename="label.png")
    file_id = upload_validated_image(img, client=mock_client)
    assert file_id == "file_test_123"
    mock_client.files.upload.assert_called_once()

    deleted = delete_file(file_id, client=mock_client)
    assert deleted is True
    mock_client.files.delete.assert_called_once()


def test_pipeline_cleans_up_on_success(sample_label):
    mock_client = MagicMock()
    mock_client.files.upload.return_value = SimpleNamespace(id="file_ok_1")
    mock_client.beta.messages.parse.return_value = SimpleNamespace(
        stop_reason="end_turn",
        parsed_output=sample_label,
        usage=SimpleNamespace(input_tokens=420, output_tokens=210),
    )

    upload = SimpleNamespace(
        file=io.BytesIO(make_image_bytes("PNG")),
        content_type="image/png",
        filename="nutrition.png",
    )
    result = run_pipeline(upload, client=mock_client, model="claude-haiku-5-5")

    assert result.product_name == "Whole Grain Oat Biscuits"
    assert result.token_usage.input_tokens == 420
    assert result.nutrition_score.is_available is True
    mock_client.files.delete.assert_called_once_with("file_ok_1", timeout=60.0)


def test_pipeline_cleans_up_on_extraction_failure():
    mock_client = MagicMock()
    mock_client.files.upload.return_value = SimpleNamespace(id="file_fail_1")
    mock_client.beta.messages.parse.return_value = SimpleNamespace(
        stop_reason="refusal",
        parsed_output=None,
        usage=SimpleNamespace(input_tokens=100, output_tokens=0),
    )

    upload = SimpleNamespace(
        file=io.BytesIO(make_image_bytes("JPEG")),
        content_type="image/jpeg",
        filename="blurry.jpg",
    )
    with pytest.raises(ExtractionError) as exc_info:
        run_pipeline(upload, client=mock_client, model="claude-haiku-5-5")

    assert exc_info.value.code == "REFUSAL"
    mock_client.files.delete.assert_called_once_with("file_fail_1", timeout=60.0)


def test_non_food_label_is_rejected(sample_label):
    not_food = sample_label.model_copy(
        update={"is_food_label": False, "rejection_reason": "Image shows a cat, not a food label."}
    )
    mock_client = MagicMock()
    mock_client.beta.messages.parse.return_value = SimpleNamespace(
        stop_reason="end_turn",
        parsed_output=not_food,
        usage=SimpleNamespace(input_tokens=200, output_tokens=40),
    )

    with pytest.raises(ExtractionError) as exc_info:
        extract_label("file_cat", client=mock_client, model="claude-haiku-5-5")

    assert exc_info.value.code == "NOT_A_FOOD_LABEL"
