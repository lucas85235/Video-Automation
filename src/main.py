"""Main entry point for the application."""

import argparse
import sys

import uvicorn

from src.config import get_settings
from src.logger import Logger


def run_server(host: str = "0.0.0.0", port: int = 8000, reload: bool = False) -> None:
    """Run the FastAPI server."""
    Logger.info(f"Starting server at http://{host}:{port}")
    uvicorn.run(
        "src.api.app:app",
        host=host,
        port=port,
        reload=reload,
    )


def run_worker() -> None:
    """Run the Celery worker."""
    from src.workers.celery_app import celery_app

    Logger.info("Starting Celery worker")
    celery_app.worker_main(["worker", "--loglevel=INFO"])


def generate_video(prompt: str, duration: int = 30) -> None:
    """Generate a video synchronously (CLI mode)."""
    from src.models.project import VideoProject
    from src.workers.pipeline import run_pipeline_sync

    Logger.info(f"Generating video for: {prompt}")

    project = VideoProject(prompt=prompt)
    output_path = run_pipeline_sync(project, duration)

    Logger.info(f"Video saved to: {output_path}")
    print(f"\n✅ Video generated successfully: {output_path}")


def main() -> None:
    """Main CLI entry point."""
    parser = argparse.ArgumentParser(
        description="Video Automation - Generate YouTube Shorts with AI"
    )

    subparsers = parser.add_subparsers(dest="command", help="Available commands")

    # Server command
    server_parser = subparsers.add_parser("server", help="Run the web server")
    server_parser.add_argument("--host", default="0.0.0.0", help="Host to bind")
    server_parser.add_argument("--port", type=int, default=8000, help="Port to bind")
    server_parser.add_argument("--reload", action="store_true", help="Enable auto-reload")

    # Worker command
    subparsers.add_parser("worker", help="Run the Celery worker")

    # Generate command
    gen_parser = subparsers.add_parser("generate", help="Generate a video (CLI mode)")
    gen_parser.add_argument("prompt", help="Video topic/theme")
    gen_parser.add_argument("--duration", type=int, default=30, help="Target duration (15-60s)")

    args = parser.parse_args()

    if args.command == "server":
        run_server(args.host, args.port, args.reload)
    elif args.command == "worker":
        run_worker()
    elif args.command == "generate":
        generate_video(args.prompt, args.duration)
    else:
        parser.print_help()
        sys.exit(1)


if __name__ == "__main__":
    main()
