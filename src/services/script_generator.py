"""Script generation service using OpenAI GPT-4."""

import json
from typing import Optional

from openai import OpenAI

from src.config import get_settings
from src.logger import Logger
from src.models.project import Scene, Script


SYSTEM_PROMPT = """Você é um roteirista especializado em criar vídeos curtos virais para YouTube Shorts e TikTok.

Seu objetivo é criar roteiros envolventes, dinâmicos e que prendam a atenção do espectador nos primeiros segundos.

Regras para o roteiro:
1. O HOOK (gancho) deve ser impactante e criar curiosidade imediata
2. Cada cena deve ter texto curto, direto e fácil de ler (máximo 2 linhas)
3. Use linguagem informal, próxima do público jovem brasileiro
4. O CTA (call-to-action) deve incentivar engajamento (curtir, comentar, seguir)
5. O total do vídeo deve ter entre 15 e 60 segundos

Você deve retornar APENAS um JSON válido no seguinte formato:
{
    "hook": "Frase de abertura impactante",
    "scenes": [
        {
            "index": 0,
            "narration_text": "Texto que aparece na tela",
            "image_prompt": "Descrição detalhada em inglês para gerar imagem com IA",
            "duration_seconds": 5.0
        }
    ],
    "call_to_action": "Frase final incentivando ação"
}

IMPORTANTE:
- Os image_prompts devem ser em INGLÊS e muito descritivos
- Inclua estilo visual desejado: "cinematic", "vibrant colors", "4K", "dramatic lighting"
- Cada cena deve ter entre 3-8 segundos
- Crie entre 3-8 cenas dependendo do tema
"""


class ScriptGenerator:
    """Generates video scripts using OpenAI GPT-4."""

    def __init__(self):
        settings = get_settings()
        self.client = OpenAI(api_key=settings.openai_api_key)
        self.model = "gpt-4o"

    def generate(
        self,
        prompt: str,
        target_duration: int = 30,
        style: Optional[str] = None,
    ) -> Script:
        """
        Generate a video script based on the given prompt.

        Args:
            prompt: Topic or theme for the video
            target_duration: Target video duration in seconds
            style: Optional style hints (e.g., "humor", "educativo", "motivacional")

        Returns:
            Script object with hook, scenes, and call_to_action
        """
        Logger.info(f"Generating script for prompt: {prompt}")

        user_message = f"""Crie um roteiro de vídeo curto sobre: {prompt}

Duração alvo: {target_duration} segundos
"""
        if style:
            user_message += f"Estilo desejado: {style}\n"

        try:
            response = self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": SYSTEM_PROMPT},
                    {"role": "user", "content": user_message},
                ],
                temperature=0.8,
                max_tokens=2000,
                response_format={"type": "json_object"},
            )

            content = response.choices[0].message.content
            Logger.debug(f"Raw GPT response: {content}")

            data = json.loads(content)

            scenes = [
                Scene(
                    index=s.get("index", i),
                    narration_text=s["narration_text"],
                    image_prompt=s["image_prompt"],
                    duration_seconds=s.get("duration_seconds", 5.0),
                )
                for i, s in enumerate(data["scenes"])
            ]

            script = Script(
                hook=data["hook"],
                scenes=scenes,
                call_to_action=data["call_to_action"],
            )

            Logger.info(
                f"Generated script with {len(scenes)} scenes, "
                f"total duration: {script.total_duration}s"
            )

            return script

        except json.JSONDecodeError as e:
            Logger.error(f"Failed to parse GPT response as JSON: {e}")
            raise ValueError("Invalid JSON response from GPT") from e
        except KeyError as e:
            Logger.error(f"Missing required field in GPT response: {e}")
            raise ValueError(f"Missing field in response: {e}") from e
        except Exception as e:
            Logger.exception(f"Script generation failed: {e}")
            raise
