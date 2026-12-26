from __future__ import annotations

import json
import os
from dataclasses import dataclass


@dataclass(frozen=True)
class Settings:
    service_account_info: dict
    drive_folder_id: str
    page_id: str
    page_token: str
    gemini_api_key: str
    gemini_model: str = "gemini-2.5-flash"
    graph_api_version: str = "v27.0"
    max_videos_per_run: int = 2

    @classmethod
    def from_env(cls) -> "Settings":
        raw = os.environ.get("GOOGLE_SERVICE_ACCOUNT_JSON", "").strip()
        if not raw:
            raise RuntimeError("Missing GitHub Secret: GOOGLE_SERVICE_ACCOUNT_JSON")
        try:
            service_account_info = json.loads(raw)
        except json.JSONDecodeError as exc:
            raise RuntimeError("GOOGLE_SERVICE_ACCOUNT_JSON must contain valid service-account JSON") from exc

        required = {
            "DRIVE_FOLDER_ID": os.environ.get("DRIVE_FOLDER_ID", "").strip(),
            "FACEBOOK_PAGE_ID": os.environ.get("FACEBOOK_PAGE_ID", "").strip(),
            "FACEBOOK_PAGE_ACCESS_TOKEN": os.environ.get("FACEBOOK_PAGE_ACCESS_TOKEN", "").strip(),
            "GEMINI_API_KEY": os.environ.get("GEMINI_API_KEY", "").strip(),
        }
        missing = [key for key, value in required.items() if not value]
        if missing:
            raise RuntimeError("Missing required GitHub Secrets: " + ", ".join(missing))

        try:
            max_videos = max(1, min(10, int(os.environ.get("MAX_VIDEOS_PER_RUN", "2"))))
        except ValueError:
            max_videos = 2

        return cls(
            service_account_info=service_account_info,
            drive_folder_id=required["DRIVE_FOLDER_ID"],
            page_id=required["FACEBOOK_PAGE_ID"],
            page_token=required["FACEBOOK_PAGE_ACCESS_TOKEN"],
            gemini_api_key=required["GEMINI_API_KEY"],
            gemini_model=os.environ.get("GEMINI_MODEL", "gemini-2.5-flash"),
            graph_api_version=os.environ.get("GRAPH_API_VERSION", "v27.0"),
            max_videos_per_run=max_videos,
        )
