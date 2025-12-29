"""End-to-end tests for the video automation pipeline."""

import pytest
from pathlib import Path
from unittest.mock import Mock, patch, MagicMock

from src.models.project import VideoProject, Script, Scene, ProjectStatus
from src.config import get_settings


class TestModels:
    """Test data models."""

    def test_scene_creation(self):
        scene = Scene(
            index=0,
            narration_text="Test narration",
            image_prompt="A beautiful sunset",
            duration_seconds=5.0,
        )
        assert scene.index == 0
        assert scene.duration_seconds == 5.0
        assert scene.image_path is None

    def test_script_creation(self):
        scenes = [
            Scene(index=0, narration_text="Scene 1", image_prompt="prompt 1", duration_seconds=5.0),
            Scene(index=1, narration_text="Scene 2", image_prompt="prompt 2", duration_seconds=5.0),
        ]
        script = Script(
            hook="Attention hook",
            scenes=scenes,
            call_to_action="Follow for more!",
        )
        assert len(script.scenes) == 2
        assert script.total_duration == 10.0

    def test_project_creation(self):
        project = VideoProject(prompt="Test video about space")
        assert project.status == ProjectStatus.PENDING
        assert project.progress == 0.0
        assert project.script is None

    def test_project_status_update(self):
        project = VideoProject(prompt="Test")
        project.update_status(ProjectStatus.GENERATING_SCRIPT, 25.0)
        assert project.status == ProjectStatus.GENERATING_SCRIPT
        assert project.progress == 25.0


class TestConfig:
    """Test configuration."""

    def test_settings_defaults(self):
        settings = get_settings()
        assert settings.video_width == 1080
        assert settings.video_height == 1920
        assert settings.video_fps == 30
        assert settings.default_video_duration == 30


class TestAssetManager:
    """Test asset manager."""

    def test_asset_manager_init(self):
        from src.services.asset_manager import AssetManager
        
        manager = AssetManager()
        assert manager.music_dir.exists()
        assert manager.fonts_dir.exists()

    def test_list_music_empty(self):
        from src.services.asset_manager import AssetManager
        
        manager = AssetManager()
        music_list = manager.list_music()
        assert isinstance(music_list, list)

    def test_list_fonts_empty(self):
        from src.services.asset_manager import AssetManager
        
        manager = AssetManager()
        fonts_list = manager.list_fonts()
        assert isinstance(fonts_list, list)


class TestAPI:
    """Test API endpoints."""

    @pytest.fixture
    def client(self):
        from fastapi.testclient import TestClient
        from src.api.app import app
        return TestClient(app)

    def test_root_endpoint(self, client):
        response = client.get("/")
        assert response.status_code == 200

    def test_list_projects_empty(self, client):
        response = client.get("/api/projects")
        assert response.status_code == 200
        assert isinstance(response.json(), list)

    def test_create_project(self, client):
        response = client.post(
            "/api/projects",
            json={"prompt": "Test video about cats", "target_duration": 30}
        )
        assert response.status_code == 200
        data = response.json()
        assert "id" in data
        assert data["prompt"] == "Test video about cats"
        assert data["status"] == "pending"

    def test_create_project_invalid(self, client):
        response = client.post(
            "/api/projects",
            json={"prompt": "ab", "target_duration": 30}  # Too short
        )
        assert response.status_code == 422

    def test_get_project_not_found(self, client):
        response = client.get("/api/projects/00000000-0000-0000-0000-000000000000")
        assert response.status_code == 404

    def test_api_docs(self, client):
        response = client.get("/docs")
        assert response.status_code == 200


class TestScriptGenerator:
    """Test script generator with mocked OpenAI."""

    @patch("src.services.script_generator.OpenAI")
    def test_script_generation_mock(self, mock_openai):
        from src.services.script_generator import ScriptGenerator

        mock_response = MagicMock()
        mock_response.choices = [
            MagicMock(message=MagicMock(content='''
            {
                "hook": "You won't believe this!",
                "scenes": [
                    {
                        "index": 0,
                        "narration_text": "First fact",
                        "image_prompt": "A stunning visual",
                        "duration_seconds": 5.0
                    }
                ],
                "call_to_action": "Follow for more!"
            }
            '''))
        ]
        
        mock_openai.return_value.chat.completions.create.return_value = mock_response

        generator = ScriptGenerator()
        script = generator.generate("Test prompt")

        assert script.hook == "You won't believe this!"
        assert len(script.scenes) == 1
        assert script.call_to_action == "Follow for more!"


class TestTTSService:
    """Test TTS service."""

    def test_list_voices(self):
        from src.services.tts_service import TTSService
        
        voices = TTSService.list_voices()
        assert "pt-BR" in voices
        assert "en-US" in voices
        assert "male" in voices["pt-BR"]
        assert "female" in voices["pt-BR"]


class TestBatchProcessor:
    """Test batch processor."""

    def test_batch_processor_init(self):
        from src.workers.batch import BatchProcessor
        
        processor = BatchProcessor()
        assert processor.jobs == {}

    def test_list_batches_empty(self):
        from src.workers.batch import BatchProcessor
        
        processor = BatchProcessor()
        batches = processor.list_batches()
        assert batches == []
