"""FastAPI application entry point."""

from pathlib import Path

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

from src.api.routes import router as api_router
from src.config import get_settings
from src.logger import Logger


def create_app() -> FastAPI:
    """Create and configure the FastAPI application."""
    settings = get_settings()

    app = FastAPI(
        title="Video Automation",
        description="Automated video generation for YouTube Shorts and TikTok",
        version="0.1.0",
        debug=settings.debug,
    )

    app.include_router(api_router)

    # Get project root directory (go up from src/api/app.py to project root)
    project_root = Path(__file__).parent.parent.parent
    static_dir = project_root / "static"
    templates_dir = project_root / "templates"

    static_dir.mkdir(exist_ok=True)
    templates_dir.mkdir(exist_ok=True)

    if static_dir.exists():
        app.mount("/static", StaticFiles(directory=str(static_dir)), name="static")

    @app.get("/")
    async def index():
        from fastapi.responses import HTMLResponse
        html_path = templates_dir / "index.html"
        if html_path.exists():
            return HTMLResponse(html_path.read_text())
        return {"message": "Video Automation API", "docs": "/docs"}

    @app.on_event("startup")
    async def startup():
        Logger.info("Starting Video Automation API")

    @app.on_event("shutdown")
    async def shutdown():
        Logger.info("Shutting down Video Automation API")

    return app


app = create_app()
