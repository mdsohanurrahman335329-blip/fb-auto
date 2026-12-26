from __future__ import annotations

import os
from pathlib import Path

from google.oauth2 import service_account
from googleapiclient.discovery import build
from googleapiclient.http import MediaIoBaseDownload

SCOPES = ["https://www.googleapis.com/auth/drive"]


class DriveStore:
    def __init__(self, service_account_info: dict, folder_id: str):
        credentials = service_account.Credentials.from_service_account_info(
            service_account_info, scopes=SCOPES
        )
        self.api = build("drive", "v3", credentials=credentials, cache_discovery=False)
        self.folder_id = folder_id
        self.processed_folder_id = os.environ.get("DRIVE_PROCESSED_FOLDER_ID", "").strip()
        if not self.processed_folder_id:
            self.processed_folder_id = self._get_or_create_processed_folder()

    def _get_or_create_processed_folder(self) -> str:
        query = (
            f"'{self.folder_id}' in parents and trashed=false "
            "and mimeType='application/vnd.google-apps.folder' and name='Published'"
        )
        response = self.api.files().list(
            q=query, fields="files(id,name)", pageSize=10
        ).execute()
        if response.get("files"):
            return response["files"][0]["id"]
        folder = self.api.files().create(
            body={
                "name": "Published",
                "mimeType": "application/vnd.google-apps.folder",
                "parents": [self.folder_id],
            },
            fields="id",
        ).execute()
        return folder["id"]

    def list_new_videos(self, limit: int) -> list[dict]:
        query = (
            f"'{self.folder_id}' in parents and trashed=false "
            "and mimeType contains 'video/'"
        )
        selected: list[dict] = []
        page_token = None
        while len(selected) < limit:
            response = self.api.files().list(
                q=query,
                pageSize=100,
                pageToken=page_token,
                orderBy="createdTime",
                fields="nextPageToken,files(id,name,mimeType,size,createdTime,appProperties)",
                supportsAllDrives=True,
                includeItemsFromAllDrives=True,
            ).execute()
            for item in response.get("files", []):
                status = (item.get("appProperties") or {}).get("fb_auto_status")
                if status not in {"published", "uploading", "review_required"}:
                    selected.append(item)
                    if len(selected) >= limit:
                        break
            page_token = response.get("nextPageToken")
            if not page_token:
                break
        return selected

    def download(self, file_id: str, name: str, destination: Path) -> Path:
        safe_name = Path(name).name
        destination.mkdir(parents=True, exist_ok=True)
        path = destination / safe_name
        request = self.api.files().get_media(fileId=file_id)
        with path.open("wb") as handle:
            downloader = MediaIoBaseDownload(handle, request, chunksize=8 * 1024 * 1024)
            done = False
            while not done:
                _, done = downloader.next_chunk()
        return path

    def set_status(self, file_id: str, status: str, video_id: str | None = None) -> None:
        properties = {"fb_auto_status": status}
        if video_id:
            properties["fb_video_id"] = video_id
        self.api.files().update(
            fileId=file_id, body={"appProperties": properties},
            fields="id,appProperties",
        ).execute()

    def move_to_published(self, file_id: str) -> None:
        metadata = self.api.files().get(fileId=file_id, fields="parents").execute()
        parents = metadata.get("parents", [])
        self.api.files().update(
            fileId=file_id,
            addParents=self.processed_folder_id,
            removeParents=",".join(parents),
            fields="id,parents",
        ).execute()
