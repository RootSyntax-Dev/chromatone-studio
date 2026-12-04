"""FastAPI application entrypoint."""

import os

# Disable OpenTelemetry SDK hooks before importing FastAPI to prevent ASGI telemetry crashes.
os.environ.setdefault("OTEL_SDK_DISABLED", "true")

from fastapi import FastAPI
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from backend.config import (
    APP_TITLE,
    APP_VERSION,
    STATIC_DIR,
    get_server_host,
    get_server_port,
)
from backend.routes import analysis, pages


def create_app() -> FastAPI:
    """Create and configure the FastAPI application instance."""
    application = FastAPI(title=APP_TITLE, version=APP_VERSION)
    application.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")
    application.include_router(pages.router)
    application.include_router(analysis.router)

    @application.get("/favicon.ico", include_in_schema=False)
    async def favicon() -> FileResponse:
        """Serve the Chromatone Studio SVG favicon so /favicon.ico never returns 404."""
        return FileResponse(str(STATIC_DIR / "favicon.svg"), media_type="image/svg+xml")

    return application


app = create_app()


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(
        "backend.main:app",
        host=get_server_host(),
        port=get_server_port(),
        reload=os.getenv("APP_ENV", "").lower() == "development",
    )
