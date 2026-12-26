from __future__ import annotations

import re
import time
from pathlib import Path

from google import genai
from google.genai import types


def _clean_title(text: str) -> str:
    value = text.strip().strip("`'\\"“”‘’")
    value = re.sub(r"^title\s*:\s*", "", value, flags=re.IGNORECASE)
    value = re.sub(r"^\s*[\"'“”‘’]|[\"'“”‘’]\s*$", "", value).strip()
    value = re.sub(r"\s+", " ", value)
    if not value or len(value) > 100 or "\n" in value:
        raise ValueError("AI did not return one valid title (maximum 100 characters)")
    return value


class GeminiTitleGenerator:
    def __init__(self, api_key: str, model: str):
        self.client = genai.Client(api_key=api_key)
        self.model = model

    def generate(self, video_path: Path) -> str:
        uploaded = self.client.files.upload(file=str(video_path))
        try:
            for _ in range(60):
                state = getattr(uploaded, "state", None)
                state_name = getattr(state, "name", str(state)).upper()
                if "ACTIVE" in state_name or "SUCCEEDED" in state_name:
                    break
                if "FAILED" in state_name:
                    raise RuntimeError("Gemini could not process this video")
                time.sleep(5)
                uploaded = self.client.files.get(name=uploaded.name)
            else:
                raise TimeoutError("Gemini video processing did not finish within five minutes")

            prompt = (
                "Watch and understand this entire video, including its spoken language and audio. "
                "Create exactly ONE accurate, engaging Facebook video title in the same language "
                "used by the video. Do not invent events, people, claims, or promises. "
                "Avoid misleading clickbait, hashtags, quotation marks, and explanations. "
                "Return only the title, no label or alternatives. Maximum 100 characters."
            )
            response = self.client.models.generate_content(
                model=self.model,
                contents=[uploaded, prompt],
                config=types.GenerateContentConfig(temperature=0.35),
            )
            return _clean_title(response.text or "")
        finally:
            try:
                self.client.files.delete(name=uploaded.name)
            except Exception:
                pass
