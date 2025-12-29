"""Image generation service using OpenAI DALL-E."""

from pathlib import Path
from uuid import UUID
import httpx
from openai import OpenAI

from src.config import get_settings
from src.logger import Logger
from src.models.project import Script


class ImageGenerator:
    """Generates images using OpenAI DALL-E 3."""

    def __init__(self):
        settings = get_settings()
        self.client = OpenAI(api_key=settings.openai_api_key)
        self.output_dir = settings.output_dir
        self.model = "dall-e-3"
        self.size = "1024x1792"  # Vertical format for Shorts

    def generate_image(
        self,
        prompt: str,
        output_path: Path,
        style: str = "vivid",
    ) -> Path:
        """
        Generate a single image from a prompt.

        Args:
            prompt: Image description prompt
            output_path: Path to save the generated image
            style: DALL-E style ("vivid" or "natural")

        Returns:
            Path to the saved image
        """
        Logger.info(f"Generating image: {prompt[:50]}...")

        enhanced_prompt = (
            f"{prompt}. "
            "High quality, detailed, professional photography style, "
            "vibrant colors, perfect for social media, vertical format 9:16 aspect ratio."
        )

        try:
            response = self.client.images.generate(
                model=self.model,
                prompt=enhanced_prompt,
                size=self.size,
                quality="standard",
                style=style,
                n=1,
            )

            image_url = response.data[0].url
            Logger.debug(f"Image URL: {image_url}")

            output_path.parent.mkdir(parents=True, exist_ok=True)
            with httpx.Client() as client:
                img_response = client.get(image_url)
                img_response.raise_for_status()
                output_path.write_bytes(img_response.content)

            Logger.info(f"Saved image to: {output_path}")
            return output_path

        except Exception as e:
            Logger.exception(f"Image generation failed: {e}")
            raise

    def generate_images_for_script(
        self,
        script: Script,
        project_id: UUID,
    ) -> Script:
        """
        Generate images for all scenes in a script.

        Args:
            script: The video script with scenes
            project_id: Project ID for organizing outputs

        Returns:
            Updated script with image paths
        """
        project_dir = self.output_dir / str(project_id) / "images"
        project_dir.mkdir(parents=True, exist_ok=True)

        Logger.info(f"Generating {len(script.scenes)} images for project {project_id}")

        for i, scene in enumerate(script.scenes):
            image_path = project_dir / f"scene_{i:02d}.png"

            try:
                self.generate_image(scene.image_prompt, image_path)
                scene.image_path = image_path
                Logger.info(f"Generated image {i + 1}/{len(script.scenes)}")
            except Exception as e:
                Logger.error(f"Failed to generate image for scene {i}: {e}")
                raise

        return script
