"""The only place that turns domain errors into HTTP responses."""

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from documind.errors import DocuMindError, ErrorCode

STATUS_BY_CODE: dict[ErrorCode, int] = {
    ErrorCode.NOT_FOUND: 404,
    ErrorCode.INVALID_INPUT: 400,
    ErrorCode.EXTRACTION_FAILED: 422,
    ErrorCode.VALIDATION_FAILED: 422,
    ErrorCode.LLM_UNAVAILABLE: 503,
    ErrorCode.INTERNAL: 500,
}


async def handle_documind_error(request: Request, exc: DocuMindError) -> JSONResponse:
    """Map a domain error to a JSON response with a stable shape.

    Args:
        request: Request that caused the error.
        exc: Raised domain error.

    Returns:
        Response with the status for the error code.
    """
    return JSONResponse(
        status_code=STATUS_BY_CODE[exc.code],
        content={"error_code": exc.code.value, "detail": exc.detail},
    )


def register_error_handlers(app: FastAPI) -> None:
    """Attach the domain error handler to the application.

    Args:
        app: Application to configure.
    """
    app.exception_handler(DocuMindError)(handle_documind_error)
