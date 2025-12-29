"""Batch processing for multiple video generation."""

from typing import Optional
from uuid import uuid4

from src.logger import Logger
from src.models.project import VideoProject, ProjectStatus
from src.workers.tasks import save_project, get_project
from src.workers.pipeline import run_full_pipeline


class BatchProcessor:
    """Handles batch video generation from multiple prompts."""

    def __init__(self):
        self.jobs: dict[str, list[str]] = {}  # batch_id -> list of project_ids

    def create_batch(
        self,
        prompts: list[str],
        target_duration: int = 30,
    ) -> tuple[str, list[str]]:
        """
        Create a batch of video generation jobs.

        Args:
            prompts: List of video prompts
            target_duration: Target duration for each video

        Returns:
            Tuple of (batch_id, list of project_ids)
        """
        batch_id = str(uuid4())
        project_ids = []

        Logger.info(f"Creating batch {batch_id} with {len(prompts)} videos")

        for prompt in prompts:
            project = VideoProject(prompt=prompt)
            save_project(project)
            project_ids.append(str(project.id))

            run_full_pipeline(project, target_duration)
            Logger.info(f"Queued project {project.id}: {prompt[:30]}...")

        self.jobs[batch_id] = project_ids

        Logger.info(f"Batch {batch_id} created with {len(project_ids)} jobs")
        return batch_id, project_ids

    def get_batch_status(self, batch_id: str) -> dict:
        """
        Get status of all jobs in a batch.

        Args:
            batch_id: Batch ID to check

        Returns:
            Dict with batch status summary
        """
        if batch_id not in self.jobs:
            return {"error": "Batch not found"}

        project_ids = self.jobs[batch_id]
        statuses = {
            "total": len(project_ids),
            "pending": 0,
            "in_progress": 0,
            "completed": 0,
            "failed": 0,
            "projects": [],
        }

        for pid in project_ids:
            project = get_project(pid)
            if not project:
                continue

            project_info = {
                "id": pid,
                "prompt": project.prompt[:50],
                "status": project.status.value,
                "progress": project.progress,
            }

            if project.status == ProjectStatus.PENDING:
                statuses["pending"] += 1
            elif project.status == ProjectStatus.COMPLETED:
                statuses["completed"] += 1
                project_info["output_path"] = str(project.output_path)
            elif project.status == ProjectStatus.FAILED:
                statuses["failed"] += 1
                project_info["error"] = project.error_message
            else:
                statuses["in_progress"] += 1

            statuses["projects"].append(project_info)

        statuses["progress"] = (
            (statuses["completed"] + statuses["failed"]) / statuses["total"] * 100
            if statuses["total"] > 0
            else 0
        )

        return statuses

    def list_batches(self) -> list[dict]:
        """List all batches with their status summaries."""
        return [
            {"batch_id": bid, "job_count": len(pids)}
            for bid, pids in self.jobs.items()
        ]


# Global batch processor instance
batch_processor = BatchProcessor()
