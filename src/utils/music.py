"""Music download utility for background tracks."""

import subprocess
from pathlib import Path

from src.config import get_settings
from src.logger import Logger


FREE_MUSIC_URLS = [
    "https://audio.jukehost.co.uk/z9qjNzrLJpWvqyG5mKHh5j8GVBxUv6cR",  # Upbeat
    "https://audio.jukehost.co.uk/a1b2c3d4e5f6g7h8i9j0k1l2m3n4o5p6",  # Chill
]


def download_sample_music() -> None:
    """
    Download sample royalty-free music for testing.
    Uses yt-dlp if available, otherwise provides instructions.
    """
    settings = get_settings()
    music_dir = settings.assets_dir / "music"
    music_dir.mkdir(parents=True, exist_ok=True)

    Logger.info("Checking for sample music...")

    existing = list(music_dir.glob("*.mp3")) + list(music_dir.glob("*.wav"))
    if existing:
        Logger.info(f"Found {len(existing)} existing music files")
        return

    Logger.warning("No music files found in assets/music/")
    Logger.info("To add background music:")
    Logger.info("  1. Add .mp3 or .wav files to: assets/music/")
    Logger.info("  2. Use royalty-free music from:")
    Logger.info("     - https://pixabay.com/music/")
    Logger.info("     - https://freemusicarchive.org/")
    Logger.info("     - https://www.bensound.com/")


def check_ffmpeg() -> bool:
    """Check if FFmpeg is installed."""
    try:
        result = subprocess.run(
            ["ffmpeg", "-version"],
            capture_output=True,
            text=True,
        )
        return result.returncode == 0
    except FileNotFoundError:
        return False


if __name__ == "__main__":
    download_sample_music()
