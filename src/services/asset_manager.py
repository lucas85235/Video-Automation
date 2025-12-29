"""Asset management for music, fonts, and templates."""

import random
from pathlib import Path

from src.config import get_settings
from src.logger import Logger


class AssetManager:
    """Manages video assets like music and fonts."""

    def __init__(self):
        settings = get_settings()
        self.assets_dir = settings.assets_dir
        self.music_dir = self.assets_dir / "music"
        self.fonts_dir = self.assets_dir / "fonts"

        self._ensure_directories()

    def _ensure_directories(self) -> None:
        """Create asset directories if they don't exist."""
        self.music_dir.mkdir(parents=True, exist_ok=True)
        self.fonts_dir.mkdir(parents=True, exist_ok=True)

    def get_random_music(self) -> Path | None:
        """
        Get a random music file from the music directory.

        Returns:
            Path to a music file, or None if no music available
        """
        music_files = list(self.music_dir.glob("*.mp3")) + list(self.music_dir.glob("*.wav"))

        if not music_files:
            Logger.warning("No music files found in assets/music/")
            return None

        selected = random.choice(music_files)
        Logger.info(f"Selected music: {selected.name}")
        return selected

    def get_font(self, name: str = "default") -> Path | None:
        """
        Get a font file by name.

        Args:
            name: Font name (without extension)

        Returns:
            Path to the font file, or None if not found
        """
        for ext in [".ttf", ".otf"]:
            font_path = self.fonts_dir / f"{name}{ext}"
            if font_path.exists():
                return font_path

        fonts = list(self.fonts_dir.glob("*.ttf")) + list(self.fonts_dir.glob("*.otf"))
        if fonts:
            Logger.info(f"Font '{name}' not found, using: {fonts[0].name}")
            return fonts[0]

        Logger.warning("No fonts found in assets/fonts/")
        return None

    def list_music(self) -> list[str]:
        """List all available music files."""
        music_files = list(self.music_dir.glob("*.mp3")) + list(self.music_dir.glob("*.wav"))
        return [f.name for f in music_files]

    def list_fonts(self) -> list[str]:
        """List all available fonts."""
        fonts = list(self.fonts_dir.glob("*.ttf")) + list(self.fonts_dir.glob("*.otf"))
        return [f.stem for f in fonts]
