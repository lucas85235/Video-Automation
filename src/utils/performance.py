"""Performance optimizations for video generation pipeline."""

import asyncio
import concurrent.futures
from functools import lru_cache
from pathlib import Path
from typing import Callable, TypeVar
from uuid import UUID

from src.logger import Logger


T = TypeVar("T")


class PerformanceConfig:
    """Performance-related configuration."""

    # Image generation
    MAX_CONCURRENT_IMAGE_REQUESTS = 3  # Limit parallel DALL-E requests
    IMAGE_CACHE_ENABLED = True

    # Video rendering
    VIDEO_RENDER_THREADS = 4  # FFmpeg threads
    VIDEO_PRESET = "medium"  # ultrafast, superfast, veryfast, faster, fast, medium, slow

    # Celery
    PREFETCH_MULTIPLIER = 1  # Process one task at a time per worker
    TASK_SOFT_TIME_LIMIT = 300  # 5 minutes soft limit
    TASK_TIME_LIMIT = 600  # 10 minutes hard limit


def run_async(coro):
    """Run async function in sync context efficiently."""
    try:
        loop = asyncio.get_running_loop()
    except RuntimeError:
        loop = None

    if loop and loop.is_running():
        return asyncio.ensure_future(coro)
    else:
        return asyncio.run(coro)


def run_in_thread_pool(func: Callable[..., T], *args, **kwargs) -> T:
    """Execute CPU-bound function in thread pool."""
    with concurrent.futures.ThreadPoolExecutor(max_workers=4) as executor:
        future = executor.submit(func, *args, **kwargs)
        return future.result()


class ImageCache:
    """Simple in-memory cache for generated images."""

    def __init__(self, max_size: int = 100):
        self._cache: dict[str, Path] = {}
        self._max_size = max_size

    def get(self, prompt_hash: str) -> Path | None:
        """Get cached image path by prompt hash."""
        return self._cache.get(prompt_hash)

    def set(self, prompt_hash: str, path: Path) -> None:
        """Cache image path."""
        if len(self._cache) >= self._max_size:
            oldest_key = next(iter(self._cache))
            del self._cache[oldest_key]
        self._cache[prompt_hash] = path

    def clear(self) -> None:
        """Clear the cache."""
        self._cache.clear()


# Global image cache
image_cache = ImageCache()


@lru_cache(maxsize=50)
def hash_prompt(prompt: str) -> str:
    """Create deterministic hash of image prompt for caching."""
    import hashlib
    return hashlib.sha256(prompt.encode()).hexdigest()[:16]


class RateLimiter:
    """Simple rate limiter for API calls."""

    def __init__(self, max_calls: int, period_seconds: float):
        self.max_calls = max_calls
        self.period = period_seconds
        self._calls: list[float] = []
        self._lock = asyncio.Lock()

    async def acquire(self) -> None:
        """Wait until rate limit allows a new call."""
        import time

        async with self._lock:
            now = time.time()
            self._calls = [t for t in self._calls if now - t < self.period]

            if len(self._calls) >= self.max_calls:
                sleep_time = self.period - (now - self._calls[0])
                if sleep_time > 0:
                    Logger.debug(f"Rate limited, sleeping {sleep_time:.2f}s")
                    await asyncio.sleep(sleep_time)

            self._calls.append(time.time())


# Rate limiters for APIs
openai_limiter = RateLimiter(max_calls=50, period_seconds=60)  # 50 calls/minute
dalle_limiter = RateLimiter(max_calls=5, period_seconds=60)  # 5 images/minute


def optimize_video_settings(duration: float, quality: str = "standard") -> dict:
    """Get optimized FFmpeg settings based on video duration and quality."""
    settings = {
        "threads": PerformanceConfig.VIDEO_RENDER_THREADS,
        "preset": PerformanceConfig.VIDEO_PRESET,
        "codec": "libx264",
        "audio_codec": "aac",
    }

    if quality == "fast":
        settings["preset"] = "ultrafast"
        settings["crf"] = 28
    elif quality == "high":
        settings["preset"] = "slow"
        settings["crf"] = 18
    else:
        settings["preset"] = "medium"
        settings["crf"] = 23

    if duration > 45:
        settings["bitrate"] = "4000k"
    else:
        settings["bitrate"] = "6000k"

    return settings


def get_optimal_worker_count() -> int:
    """Calculate optimal number of Celery workers based on system resources."""
    import os

    cpu_count = os.cpu_count() or 4
    return max(2, min(cpu_count - 1, 8))


Logger.info(f"Performance module loaded. Optimal workers: {get_optimal_worker_count()}")
