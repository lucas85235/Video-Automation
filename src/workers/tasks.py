"""Celery task definitions for video generation pipeline."""

from pathlib import Path
from uuid import UUID

from celery import shared_task

from src.logger import Logger
from src.models.project import Script, VideoProject, ProjectStatus
from src.services.script_generator import ScriptGenerator
from src.services.image_generator import ImageGenerator
from src.services.video_editor import VideoEditor


# In-memory project store (replace with database in production)
_projects: dict[str, VideoProject] = {}


def get_project(project_id: str) -> VideoProject | None:
    """Get a project by ID."""
    return _projects.get(project_id)


def save_project(project: VideoProject) -> None:
    """Save a project."""
    _projects[str(project.id)] = project


@shared_task(bind=True, name="src.workers.tasks.generate_script")
def generate_script(self, project_id: str, prompt: str, target_duration: int = 30) -> dict:
    """
    Generate a video script from a prompt.

    Args:
        project_id: Project UUID as string
        prompt: Topic/theme for the video
        target_duration: Target video duration in seconds

    Returns:
        Serialized Script object
    """
    Logger.info(f"Task generate_script started for project {project_id}")

    project = get_project(project_id)
    if project:
        project.update_status(ProjectStatus.GENERATING_SCRIPT, 10.0)
        save_project(project)

    try:
        generator = ScriptGenerator()
        script = generator.generate(prompt, target_duration)

        if project:
            project.script = script
            project.update_status(ProjectStatus.GENERATING_SCRIPT, 25.0)
            save_project(project)

        Logger.info(f"Script generated with {len(script.scenes)} scenes")
        return script.model_dump(mode="json")

    except Exception as e:
        Logger.exception(f"Script generation failed: {e}")
        if project:
            project.update_status(ProjectStatus.FAILED)
            project.error_message = str(e)
            save_project(project)
        raise


@shared_task(bind=True, name="src.workers.tasks.generate_images")
def generate_images(self, script_data: dict, project_id: str) -> dict:
    """
    Generate images for all scenes in a script.

    Note: In a Celery chain, the result of the previous task is passed as the
    FIRST argument, so script_data comes before project_id.

    Args:
        script_data: Serialized Script object (from previous task)
        project_id: Project UUID as string

    Returns:
        Updated Script with image paths
    """
    Logger.info(f"Task generate_images started for project {project_id}")

    project = get_project(project_id)
    if project:
        project.update_status(ProjectStatus.GENERATING_IMAGES, 30.0)
        save_project(project)

    try:
        script = Script.model_validate(script_data)
        generator = ImageGenerator()

        project_uuid = UUID(project_id)
        updated_script = generator.generate_images_for_script(script, project_uuid)

        if project:
            project.script = updated_script
            project.update_status(ProjectStatus.GENERATING_IMAGES, 70.0)
            save_project(project)

        Logger.info(f"Generated {len(updated_script.scenes)} images")

        # Convert paths to strings for JSON serialization
        result = updated_script.model_dump(mode="json")
        for scene in result["scenes"]:
            if scene.get("image_path"):
                scene["image_path"] = str(scene["image_path"])

        return result

    except Exception as e:
        Logger.exception(f"Image generation failed: {e}")
        if project:
            project.update_status(ProjectStatus.FAILED)
            project.error_message = str(e)
            save_project(project)
        raise


@shared_task(bind=True, name="src.workers.tasks.render_video")
def render_video(self, script_data: dict, project_id: str) -> str:
    """
    Render the final video from a script with images.

    Note: In a Celery chain, the result of the previous task is passed as the
    FIRST argument, so script_data comes before project_id.

    Args:
        script_data: Serialized Script with image paths (from previous task)
        project_id: Project UUID as string

    Returns:
        Path to the rendered video file
    """
    Logger.info(f"Task render_video started for project {project_id}")

    project = get_project(project_id)
    if project:
        project.update_status(ProjectStatus.RENDERING, 75.0)
        save_project(project)

    try:
        script = Script.model_validate(script_data)

        # Restore Path objects from strings
        for scene in script.scenes:
            if scene.image_path:
                scene.image_path = Path(str(scene.image_path))

        editor = VideoEditor()
        project_uuid = UUID(project_id)
        output_path = editor.render_video(script, project_uuid)

        if project:
            project.output_path = output_path
            project.update_status(ProjectStatus.COMPLETED, 100.0)
            save_project(project)

        Logger.info(f"Video rendered: {output_path}")
        return str(output_path)

    except Exception as e:
        Logger.exception(f"Video rendering failed: {e}")
        if project:
            project.update_status(ProjectStatus.FAILED)
            project.error_message = str(e)
            save_project(project)
        raise
