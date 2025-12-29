"""Pipeline orchestration using Celery chains."""

from celery import chain

from src.logger import Logger
from src.models.project import VideoProject, ProjectStatus
from src.workers.celery_app import celery_app
from src.workers.tasks import (
    generate_script,
    generate_images,
    render_video,
    save_project,
)


def run_full_pipeline(project: VideoProject, target_duration: int = 30) -> str:
    """
    Execute the full video generation pipeline.

    Args:
        project: VideoProject with prompt
        target_duration: Target video duration

    Returns:
        Celery task ID for tracking
    """
    Logger.info(f"Starting pipeline for project {project.id}")

    save_project(project)

    # Chain: script -> images -> render
    pipeline = chain(
        generate_script.s(str(project.id), project.prompt, target_duration),
        generate_images.s(str(project.id)),
        render_video.s(str(project.id)),
    )

    result = pipeline.apply_async()
    Logger.info(f"Pipeline started with task ID: {result.id}")

    return result.id


def run_pipeline_sync(project: VideoProject, target_duration: int = 30) -> str:
    """
    Execute the pipeline synchronously (for testing/CLI).

    Args:
        project: VideoProject with prompt
        target_duration: Target video duration

    Returns:
        Path to the rendered video
    """
    Logger.info(f"Running synchronous pipeline for project {project.id}")

    save_project(project)

    project.update_status(ProjectStatus.GENERATING_SCRIPT, 5.0)
    save_project(project)
    script_data = generate_script(str(project.id), project.prompt, target_duration)

    project.update_status(ProjectStatus.GENERATING_IMAGES, 30.0)
    save_project(project)
    script_with_images = generate_images(str(project.id), script_data)

    project.update_status(ProjectStatus.RENDERING, 75.0)
    save_project(project)
    output_path = render_video(str(project.id), script_with_images)

    Logger.info(f"Pipeline completed: {output_path}")
    return output_path
