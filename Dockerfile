FROM python:3.11-slim

WORKDIR /app

# Install system dependencies for MoviePy/FFmpeg
RUN apt-get update && apt-get install -y --no-install-recommends \
    ffmpeg \
    libsm6 \
    libxext6 \
    && rm -rf /var/lib/apt/lists/*

# Install Python dependencies
COPY pyproject.toml .
RUN pip install --no-cache-dir .

# Copy application code
COPY src/ src/
COPY templates/ templates/
COPY static/ static/

# Create output directories
RUN mkdir -p outputs assets

EXPOSE 8000

CMD ["python", "-m", "src.main", "server"]
