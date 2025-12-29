"""Video editor service using MoviePy 2.x."""

from pathlib import Path
from uuid import UUID

from moviepy import (
    AudioFileClip,
    CompositeVideoClip,
    ImageClip,
    TextClip,
    concatenate_videoclips,
    concatenate_audioclips,
)

from src.config import get_settings
from src.logger import Logger
from src.models.project import Script
from src.services.asset_manager import AssetManager


class VideoEditor:
    """Creates videos from scripts and images using MoviePy."""

    def __init__(self):
        settings = get_settings()
        self.width = settings.video_width
        self.height = settings.video_height
        self.fps = settings.video_fps
        self.output_dir = settings.output_dir
        self.asset_manager = AssetManager()

    def _create_text_clip(
        self,
        text: str,
        duration: float,
        font_size: int = 60,
        position: str = "bottom",
    ) -> TextClip:
        """Create a text overlay clip with styling."""
        font = self.asset_manager.get_font("default")
        font_path = str(font) if font else None

        txt_clip = TextClip(
            text=text,
            font_size=font_size,
            font=font_path,
            color="white",
            stroke_color="black",
            stroke_width=2,
            size=(self.width - 80, None),
            method="caption",
            text_align="center",
            duration=duration,
        )

        if position == "bottom":
            txt_clip = txt_clip.with_position(("center", self.height - 250))
        elif position == "center":
            txt_clip = txt_clip.with_position("center")
        elif position == "top":
            txt_clip = txt_clip.with_position(("center", 100))

        return txt_clip

    def _create_scene_clip(
        self,
        image_path: Path,
        text: str,
        duration: float,
    ) -> CompositeVideoClip:
        """
        Create a video clip from an image with text overlay.

        Args:
            image_path: Path to the scene image
            text: Text to overlay
            duration: Duration in seconds

        Returns:
            Composite video clip with image and text
        """
        img_clip = ImageClip(str(image_path), duration=duration)
        img_clip = img_clip.resized(height=self.height)

        if img_clip.w < self.width:
            img_clip = img_clip.resized(width=self.width)

        img_clip = img_clip.with_position("center")

        txt_clip = self._create_text_clip(text, duration)

        return CompositeVideoClip(
            [img_clip, txt_clip],
            size=(self.width, self.height),
        ).with_duration(duration)

    def render_video(
        self,
        script: Script,
        project_id: UUID,
        music_path: Path | None = None,
    ) -> Path:
        """
        Render the final video from a script with images.

        Args:
            script: Script with scenes and image paths
            project_id: Project ID for output path
            music_path: Optional background music path

        Returns:
            Path to the rendered video file
        """
        Logger.info(f"Rendering video for project {project_id}")

        scene_clips = []

        if script.scenes and script.scenes[0].image_path:
            hook_clip = self._create_text_clip(
                script.hook,
                duration=3.0,
                font_size=70,
                position="center",
            )
            hook_bg = (
                ImageClip(str(script.scenes[0].image_path), duration=3.0)
                .resized(height=self.height)
                .with_position("center")
                .with_effects([lambda clip: clip.with_opacity(0.5)])
            )

            hook_composite = CompositeVideoClip(
                [hook_bg, hook_clip],
                size=(self.width, self.height)
            ).with_duration(3.0)
            scene_clips.append(hook_composite)

        for scene in script.scenes:
            if not scene.image_path or not scene.image_path.exists():
                Logger.warning(f"Scene {scene.index} missing image, skipping")
                continue

            clip = self._create_scene_clip(
                scene.image_path,
                scene.narration_text,
                scene.duration_seconds,
            )
            scene_clips.append(clip)

        if script.scenes and script.scenes[-1].image_path:
            cta_clip = self._create_text_clip(
                script.call_to_action,
                duration=3.0,
                font_size=65,
                position="center",
            )
            cta_bg = (
                ImageClip(str(script.scenes[-1].image_path), duration=3.0)
                .resized(height=self.height)
                .with_position("center")
                .with_effects([lambda clip: clip.with_opacity(0.7)])
            )
            cta_composite = CompositeVideoClip(
                [cta_bg, cta_clip],
                size=(self.width, self.height)
            ).with_duration(3.0)
            scene_clips.append(cta_composite)

        if not scene_clips:
            raise ValueError("No valid scene clips to render")

        final_video = concatenate_videoclips(scene_clips, method="compose")

        if music_path is None:
            music_path = self.asset_manager.get_random_music()

        if music_path and music_path.exists():
            Logger.info(f"Adding background music: {music_path.name}")
            audio = AudioFileClip(str(music_path))

            if audio.duration < final_video.duration:
                loops_needed = int(final_video.duration / audio.duration) + 1
                audio = concatenate_audioclips([audio] * loops_needed)

            audio = audio.subclipped(0, final_video.duration)
            audio = audio.with_volume_scaled(0.3)
            final_video = final_video.with_audio(audio)

        output_path = self.output_dir / str(project_id) / "final_video.mp4"
        output_path.parent.mkdir(parents=True, exist_ok=True)

        Logger.info(f"Writing video to: {output_path}")
        final_video.write_videofile(
            str(output_path),
            fps=self.fps,
            codec="libx264",
            audio_codec="aac",
            preset="medium",
            threads=4,
        )

        Logger.info(f"Video rendered successfully: {output_path}")
        return output_path
