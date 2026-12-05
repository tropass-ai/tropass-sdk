import http

from fastapi.testclient import TestClient

from tropass_sdk.schemas import MLModelResponseSchema, ModelPanelOutputSchema, ModelUsageSchema
from tropass_sdk.schemas import model_contract_schema as schemas
from tropass_sdk.server import ModelServer


REQUEST_DATA = {
    "model_input": {"test_field": ["test_value"]},
    "common_resources": {"files_directory_path": "/tmp/test"},  # noqa: S108
}


def test_response_without_usage_parses_as_before() -> None:
    response = MLModelResponseSchema.model_validate(
        {"panel_items": [{"panel_output_name": "result", "panel_type": "text"}]},
    )

    assert response.usage == []
    assert response.model_dump() == {
        "panel_items": [
            {
                "panel_output_name": "result",
                "panel_type": "text",
                "primary_data": None,
                "descriptions": [],
                "attachments": [],
                "panel_show_order": None,
            },
        ],
    }


def test_response_with_usage_keeps_fields_and_skips_unknown_ones() -> None:
    response = MLModelResponseSchema.model_validate(
        {
            "panel_items": [],
            "usage": [
                {
                    "kind": "llm",
                    "model": "qwen35-35b-a3b",
                    "operation": "Протокол",
                    "calls": 9,
                    "calls_without_usage": 1,
                    "input_tokens": 41000,
                    "output_tokens": 5200,
                    "cached_input_tokens": 1200,
                    "duration_ms": 73000,
                    "prompt_text": "не должен сохраниться",
                },
                {"kind": "asr", "model": "gigaam-rnnt+diar", "media_duration_ms": 1500, "cache": "hit"},
            ],
        },
    )

    assert response.usage == [
        ModelUsageSchema(
            kind="llm",
            model="qwen35-35b-a3b",
            operation="Протокол",
            calls=9,
            calls_without_usage=1,
            input_tokens=41000,
            output_tokens=5200,
            cached_input_tokens=1200,
            duration_ms=73000,
        ),
        ModelUsageSchema(kind="asr", model="gigaam-rnnt+diar", media_duration_ms=1500, cache="hit"),
    ]
    assert "prompt_text" not in response.model_dump_json()


def model_with_usage(
    _model_input: schemas.MODEL_INPUT_TYPE,
    _common_resources: schemas.COMMON_RESOURCES_TYPE,
    _request_metadata: schemas.MLModelRequestMetadataSchema | None = None,
) -> dict[str, object]:
    return {
        "panel_items": [ModelPanelOutputSchema(panel_output_name="result", panel_type="text").model_dump()],
        "usage": [{"kind": "llm", "model": "qwen", "input_tokens": 10, "output_tokens": 5}],
    }


def test_server_returns_usage_from_model() -> None:
    client = TestClient(
        ModelServer(
            model_func=model_with_usage,  # type: ignore[arg-type]
            model_name="test-model",
            model_description="test-description",
            model_version="1.0.0",
        ).build_application(),
    )

    response = client.post("/prediction", json=REQUEST_DATA)

    assert response.status_code == http.HTTPStatus.OK
    assert response.json()["usage"] == [
        {
            "kind": "llm",
            "model": "qwen",
            "operation": None,
            "calls": 0,
            "calls_without_usage": 0,
            "input_tokens": 10,
            "output_tokens": 5,
            "cached_input_tokens": 0,
            "duration_ms": 0,
            "media_duration_ms": None,
            "cache": None,
        },
    ]
