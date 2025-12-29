"""Text-to-Speech service using Edge-TTS (free Microsoft TTS)."""

import asyncio
from pathlib import Path
from uuid import UUID

import edge_tts

from src.config import get_settings
from src.logger import Logger
from src.models.project import Script


class TTSService:
    """Generates speech audio from text using Edge-TTS."""

    VOICES = {
        "pt-BR": {
            "male": "pt-BR-AntonioNeural",
            "female": "pt-BR-FranciscaNeural",
        },
        "en-US": {
            "male": "en-US-GuyNeural",
            "female": "en-US-JennyNeural",
        },
    }

    def __init__(self):
        settings = get_settings()
        self.output_dir = settings.output_dir
        self.default_voice = self.VOICES["pt-BR"]["male"]

    async def _generate_audio_async(
        self,
        text: str,
        output_path: Path,
        voice: str | None = None,
        rate: str = "+0%",
    ) -> Path:
        """Generate audio from text asynchronously."""
        voice = voice or self.default_voice

        communicate = edge_tts.Communicate(text, voice, rate=rate)
        await communicate.save(str(output_path))

        return output_path

    def generate_audio(
        self,
        text: str,
        output_path: Path,
        voice: str | None = None,
        rate: str = "+0%",
    ) -> Path:
        """
        Generate audio from text.

        Args:
            text: Text to convert to speech
            output_path: Path to save the audio file
            voice: Voice ID (default: pt-BR-AntonioNeural)
            rate: Speech rate (e.g., "+10%", "-10%")

        Returns:
            Path to the generated audio file
        """
        Logger.info(f"Generating TTS audio: {text[:50]}...")

        output_path.parent.mkdir(parents=True, exist_ok=True)

        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        try:
            result = loop.run_until_complete(
                self._generate_audio_async(text, output_path, voice, rate)
            )
        finally:
            loop.close()

        Logger.info(f"TTS audio saved to: {output_path}")
        return result

    def generate_audio_for_script(
        self,
        script: Script,
        project_id: UUID,
        voice: str | None = None,
    ) -> list[Path]:
        """
        Generate audio for all scenes in a script.

        Args:
            script: The video script
            project_id: Project ID for organizing outputs
            voice: Voice ID to use

        Returns:
            List of paths to generated audio files
        """
        project_dir = self.output_dir / str(project_id) / "audio"
        project_dir.mkdir(parents=True, exist_ok=True)

        audio_files = []

        hook_path = project_dir / "hook.mp3"
        self.generate_audio(script.hook, hook_path, voice)
        audio_files.append(hook_path)

        for i, scene in enumerate(script.scenes):
            scene_path = project_dir / f"scene_{i:02d}.mp3"
            self.generate_audio(scene.narration_text, scene_path, voice)
            audio_files.append(scene_path)

        cta_path = project_dir / "cta.mp3"
        self.generate_audio(script.call_to_action, cta_path, voice)
        audio_files.append(cta_path)

        Logger.info(f"Generated {len(audio_files)} audio files")
        return audio_files

    @classmethod
    def list_voices(cls) -> dict:
        """List available voices by language."""
        return cls.VOICES
