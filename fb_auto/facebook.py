from __future__ import annotations

from pathlib import Path

import requests


class FacebookPublisher:
    def __init__(self, page_id: str, page_token: str, api_version: str):
        self.page_id = page_id
        self.page_token = page_token
        self.base_url = f"https://graph-video.facebook.com/{api_version}/{page_id}/videos"

    def _post(self, data: dict, files: dict | None = None) -> dict:
        payload = {**data, "access_token": self.page_token}
        response = requests.post(
            self.base_url, data=payload, files=files, timeout=(30, 300)
        )
        try:
            body = response.json()
        except ValueError:
            body = {"message": response.text[:1000]}
        if not response.ok or "error" in body:
            raise RuntimeError(f"Meta Graph API error: {body}")
        return body

    def publish(self, video_path: Path, title: str) -> str:
        file_size = video_path.stat().st_size
        if file_size <= 0:
            raise ValueError("Video file is empty")

        # Resumable upload: start -> transfer chunks -> finish/publish.
        started = self._post({
            "upload_phase": "start",
            "file_size": str(file_size),
            "title": title,
        })
        session_id = started.get("upload_session_id")
        if not session_id:
            raise RuntimeError(f"Meta did not return an upload session: {started}")

        start_offset = int(started.get("start_offset", 0))
        end_offset = int(started.get("end_offset", 0))
        with video_path.open("rb") as handle:
            while start_offset < end_offset:
                length = end_offset - start_offset
                handle.seek(start_offset)
                chunk = handle.read(length)
                if not chunk:
                    raise RuntimeError("Could not read the next upload chunk")
                transferred = self._post(
                    {
                        "upload_phase": "transfer",
                        "upload_session_id": session_id,
                        "start_offset": str(start_offset),
                    },
                    files={"video_file_chunk": ("chunk.bin", chunk, "application/octet-stream")},
                )
                next_start = int(transferred.get("start_offset", -1))
                next_end = int(transferred.get("end_offset", -1))
                if next_start < 0 or next_end < next_start:
                    raise RuntimeError(f"Invalid Meta chunk response: {transferred}")
                if next_start == start_offset and next_end == end_offset:
                    raise RuntimeError("Meta upload made no progress")
                start_offset, end_offset = next_start, next_end

        finished = self._post({
            "upload_phase": "finish",
            "upload_session_id": session_id,
            "title": title,
            "published": "true",
        })
        video_id = finished.get("video_id") or finished.get("id")
        if not video_id:
            raise RuntimeError(f"Meta did not confirm the published video: {finished}")
        return str(video_id)
