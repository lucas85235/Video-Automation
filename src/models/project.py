"""Data models for video projects and scripts."""

from datetime import datetime
from enum import Enum
from pathlib import Path
from typing import Optional
from uuid import UUID, uuid4

from pydantic import BaseModel, Field


class ProjectStatus(str, Enum):
    """Status of a video project."""

    PENDING = "pending"
    GENERATING_SCRIPT = "generating_script"
    GENERATING_IMAGES = "generating_images"
    GENERATING_AUDIO = "generating_audio"
    RENDERING = "rendering"
    COMPLETED = "completed"
    FAILED = "failed"


class Scene(BaseModel):
    """A single scene in the video script."""

    index: int
    narration_text: str = Field(description="Text to display/narrate for this scene")
    image_prompt: str = Field(description="AI prompt to generate the scene image")
    duration_seconds: float = Field(default=5.0, ge=2.0, le=15.0)
    image_path: Optional[Path] = None


class Script(BaseModel):
    """Video script with hook, scenes, and CTA."""

    hook: str = Field(description="Attention-grabbing opening line")
    scenes: list[Scene] = Field(default_factory=list)
    call_to_action: str = Field(description="Closing call-to-action")
    total_duration: float = Field(default=0.0)

    def model_post_init(self, __context) -> None:
        if self.scenes:
            self.total_duration = sum(s.duration_seconds for s in self.scenes)


class VideoProject(BaseModel):
    """A video generation project."""

    id: UUID = Field(default_factory=uuid4)
    prompt: str = Field(description="User's initial topic/prompt")
    status: ProjectStatus = ProjectStatus.PENDING
    progress: float = Field(default=0.0, ge=0.0, le=100.0)
    script: Optional[Script] = None
    music_path: Optional[Path] = None
    output_path: Optional[Path] = None
    error_message: Optional[str] = None
    created_at: datetime = Field(default_factory=datetime.now)
    updated_at: datetime = Field(default_factory=datetime.now)

    def update_status(self, status: ProjectStatus, progress: float = None) -> None:
        self.status = status
        if progress is not None:
            self.progress = progress
        self.updated_at = datetime.now()
