"""Image generation service with multiple providers."""

from pathlib import Path
from uuid import UUID
from abc import ABC, abstractmethod
import base64

import httpx
from openai import OpenAI

from src.config import get_settings
from src.logger import Logger
from src.models.project import Script


class ImageGeneratorBase(ABC):
    """Base class for image generators."""

    @abstractmethod
    def generate_image(self, prompt: str, output_path: Path) -> Path:
        """Generate a single image from a prompt."""
        pass


class OpenAIImageGenerator(ImageGeneratorBase):
    """Generates images using OpenAI DALL-E 3."""

    def __init__(self):
        settings = get_settings()
        self.client = OpenAI(api_key=settings.openai_api_key)
        self.model = "dall-e-3"
        self.size = "1024x1792"  # Vertical format for Shorts

    def generate_image(
        self,
        prompt: str,
        output_path: Path,
        style: str = "vivid",
    ) -> Path:
        """Generate a single image from a prompt using DALL-E."""
        Logger.info(f"[DALL-E] Generating image: {prompt[:50]}...")

        enhanced_prompt = (
            f"{prompt}. "
            "High quality, detailed, professional photography style, "
            "vibrant colors, perfect for social media, vertical format 9:16 aspect ratio."
        )

        response = self.client.images.generate(
            model=self.model,
            prompt=enhanced_prompt,
            size=self.size,
            quality="standard",
            style=style,
            n=1,
        )

        image_url = response.data[0].url

        output_path.parent.mkdir(parents=True, exist_ok=True)
        with httpx.Client() as client:
            img_response = client.get(image_url)
            img_response.raise_for_status()
            output_path.write_bytes(img_response.content)

        Logger.info(f"[DALL-E] Saved image to: {output_path}")
        return output_path


class LocalSDImageGenerator(ImageGeneratorBase):
    """Generates images using local Stable Diffusion WebUI API (AUTOMATIC1111)."""

    def __init__(self):
        settings = get_settings()
        self.base_url = settings.local_sd_url
        self.width = 576  # 9:16 aspect ratio
        self.height = 1024

    def generate_image(
        self,
        prompt: str,
        output_path: Path,
        negative_prompt: str = "low quality, blurry, distorted, deformed",
    ) -> Path:
        """Generate image using local Stable Diffusion."""
        Logger.info(f"[Local SD] Generating image: {prompt[:50]}...")

        enhanced_prompt = (
            f"{prompt}, "
            "high quality, detailed, professional photography, "
            "vibrant colors, 8k, masterpiece, best quality"
        )

        payload = {
            "prompt": enhanced_prompt,
            "negative_prompt": negative_prompt,
            "width": self.width,
            "height": self.height,
            "steps": 20,
            "cfg_scale": 7,
            "sampler_name": "DPM++ 2M Karras",
        }

        try:
            with httpx.Client(timeout=120) as client:
                response = client.post(
                    f"{self.base_url}/sdapi/v1/txt2img",
                    json=payload,
                )
                response.raise_for_status()
                result = response.json()

            image_data = base64.b64decode(result["images"][0])

            output_path.parent.mkdir(parents=True, exist_ok=True)
            output_path.write_bytes(image_data)

            Logger.info(f"[Local SD] Saved image to: {output_path}")
            return output_path

        except httpx.ConnectError:
            Logger.error(
                f"Cannot connect to Stable Diffusion at {self.base_url}. "
                "Make sure AUTOMATIC1111 WebUI is running with --api flag."
            )
            raise
        except Exception as e:
            Logger.exception(f"[Local SD] Image generation failed: {e}")
            raise


class ImageGenerator:
    """Factory class that creates the appropriate image generator based on config."""

    def __init__(self):
        settings = get_settings()
        self.provider = settings.image_provider
        self.output_dir = settings.output_dir

        if self.provider == "local":
            self._generator = LocalSDImageGenerator()
            Logger.info("Using local Stable Diffusion for image generation")
        else:
            self._generator = OpenAIImageGenerator()
            Logger.info("Using OpenAI DALL-E for image generation")

    def generate_image(self, prompt: str, output_path: Path) -> Path:
        """Generate a single image."""
        return self._generator.generate_image(prompt, output_path)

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
