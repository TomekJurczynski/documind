"""FastAPI application factory."""

from fastapi import FastAPI

from documind.api.errors import register_error_handlers
from documind.config import get_settings
from documind.observability import configure_logging


def create_app() -> FastAPI:
    """Build the DocuMind API application.

    Returns:
        Configured FastAPI application.
    """
    settings = get_settings()
    configure_logging(settings.log_level, settings.log_json)

    app = FastAPI(title="DocuMind")
    register_error_handlers(app)

    @app.get("/health")
    async def health() -> dict[str, str]:
        return {"status": "ok"}

    return app
