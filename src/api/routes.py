"""FastAPI routes for video automation API."""

from pathlib import Path
from typing import Optional
from uuid import UUID

from fastapi import APIRouter, HTTPException, BackgroundTasks
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field

from src.logger import Logger
from src.models.project import VideoProject, ProjectStatus
from src.workers.tasks import get_project, save_project
from src.workers.pipeline import run_full_pipeline, run_pipeline_sync


router = APIRouter(prefix="/api", tags=["projects"])


class CreateProjectRequest(BaseModel):
    """Request to create a new video project."""

    prompt: str = Field(min_length=5, max_length=500, description="Video topic/theme")
    target_duration: int = Field(default=30, ge=15, le=60, description="Target duration in seconds")


class ProjectResponse(BaseModel):
    """Response with project details."""

    id: UUID
    prompt: str
    status: ProjectStatus
    progress: float
    error_message: Optional[str] = None
    output_path: Optional[str] = None


@router.post("/projects", response_model=ProjectResponse)
async def create_project(request: CreateProjectRequest) -> ProjectResponse:
    """Create a new video generation project."""
    Logger.info(f"Creating project with prompt: {request.prompt[:50]}...")

    project = VideoProject(prompt=request.prompt)
    save_project(project)

    Logger.info(f"Created project {project.id}")

    return ProjectResponse(
        id=project.id,
        prompt=project.prompt,
        status=project.status,
        progress=project.progress,
    )


@router.post("/projects/{project_id}/generate")
async def start_generation(
    project_id: UUID,
    background_tasks: BackgroundTasks,
    sync: bool = False,
) -> dict:
    """Start video generation for a project."""
    project = get_project(str(project_id))

    if not project:
        raise HTTPException(status_code=404, detail="Project not found")

    if project.status not in [ProjectStatus.PENDING, ProjectStatus.FAILED]:
        raise HTTPException(
            status_code=400,
            detail=f"Cannot start generation, project status is: {project.status}",
        )

    Logger.info(f"Starting generation for project {project_id}")

    if sync:
        output_path = run_pipeline_sync(project)
        return {"status": "completed", "output_path": output_path}
    else:
        task_id = run_full_pipeline(project)
        return {"status": "started", "task_id": task_id}


@router.get("/projects/{project_id}", response_model=ProjectResponse)
async def get_project_status(project_id: UUID) -> ProjectResponse:
    """Get project status and details."""
    project = get_project(str(project_id))

    if not project:
        raise HTTPException(status_code=404, detail="Project not found")

    return ProjectResponse(
        id=project.id,
        prompt=project.prompt,
        status=project.status,
        progress=project.progress,
        error_message=project.error_message,
        output_path=str(project.output_path) if project.output_path else None,
    )


@router.get("/projects/{project_id}/download")
async def download_video(project_id: UUID) -> FileResponse:
    """Download the generated video."""
    project = get_project(str(project_id))

    if not project:
        raise HTTPException(status_code=404, detail="Project not found")

    if project.status != ProjectStatus.COMPLETED:
        raise HTTPException(
            status_code=400,
            detail=f"Video not ready, status: {project.status}",
        )

    if not project.output_path or not project.output_path.exists():
        raise HTTPException(status_code=404, detail="Video file not found")

    return FileResponse(
        project.output_path,
        media_type="video/mp4",
        filename=f"video_{project_id}.mp4",
    )


@router.get("/projects")
async def list_projects() -> list[ProjectResponse]:
    """List all projects."""
    from src.workers.tasks import _projects

    return [
        ProjectResponse(
            id=p.id,
            prompt=p.prompt,
            status=p.status,
            progress=p.progress,
            error_message=p.error_message,
            output_path=str(p.output_path) if p.output_path else None,
        )
        for p in _projects.values()
    ]


# ============== Batch Processing Routes ==============

class BatchRequest(BaseModel):
    """Request to create a batch of video projects."""

    prompts: list[str] = Field(min_length=1, max_length=50)
    target_duration: int = Field(default=30, ge=15, le=60)


class BatchResponse(BaseModel):
    """Response with batch details."""

    batch_id: str
    job_count: int
    project_ids: list[str]


@router.post("/batch", response_model=BatchResponse)
async def create_batch(request: BatchRequest) -> BatchResponse:
    """Create a batch of video generation jobs."""
    from src.workers.batch import batch_processor

    Logger.info(f"Creating batch with {len(request.prompts)} prompts")

    batch_id, project_ids = batch_processor.create_batch(
        request.prompts,
        request.target_duration,
    )

    return BatchResponse(
        batch_id=batch_id,
        job_count=len(project_ids),
        project_ids=project_ids,
    )


@router.get("/batch/{batch_id}")
async def get_batch_status(batch_id: str) -> dict:
    """Get status of a batch job."""
    from src.workers.batch import batch_processor

    return batch_processor.get_batch_status(batch_id)


@router.get("/batches")
async def list_batches() -> list[dict]:
    """List all batches."""
    from src.workers.batch import batch_processor

    return batch_processor.list_batches()

