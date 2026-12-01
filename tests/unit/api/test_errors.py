import pytest
from fastapi import FastAPI
from httpx import ASGITransport, AsyncClient

from documind.api.errors import register_error_handlers
from documind.errors import (
    DocuMindError,
    ErrorCode,
    ExtractionError,
    LLMUnavailable,
    NotFound,
    ValidationFailed,
)


@pytest.mark.parametrize(
    ("error", "status", "code"),
    [
        (NotFound("x"), 404, "not_found"),
        (DocuMindError(ErrorCode.INVALID_INPUT, "x"), 400, "invalid_input"),
        (ExtractionError("x"), 422, "extraction_failed"),
        (ValidationFailed("x"), 422, "validation_failed"),
        (LLMUnavailable("x"), 503, "llm_unavailable"),
        (DocuMindError(ErrorCode.INTERNAL, "x"), 500, "internal"),
    ],
)
async def test_error_code_maps_to_status(error: DocuMindError, status: int, code: str) -> None:
    app = FastAPI()
    register_error_handlers(app)

    @app.get("/boom")
    async def boom() -> None:
        raise error

    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        response = await client.get("/boom")

    assert response.status_code == status
    assert response.json() == {"error_code": code, "detail": "x"}
