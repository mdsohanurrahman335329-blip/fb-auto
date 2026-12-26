from __future__ import annotations

import logging
import tempfile
from pathlib import Path

from fb_auto.config import Settings
from fb_auto.drive import DriveStore
from fb_auto.facebook import FacebookPublisher
from fb_auto.titles import GeminiTitleGenerator

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(message)s",
)
log = logging.getLogger("fb-auto")


def main() -> int:
    settings = Settings.from_env()
    drive = DriveStore(settings.service_account_info, settings.drive_folder_id)
    title_engine = GeminiTitleGenerator(settings.gemini_api_key, settings.gemini_model)
    publisher = FacebookPublisher(
        settings.page_id, settings.page_token, settings.graph_api_version
    )

    videos = drive.list_new_videos(settings.max_videos_per_run)
    if not videos:
        log.info("No new videos found.")
        return 0

    failures = 0
    with tempfile.TemporaryDirectory(prefix="fb-auto-") as temp_dir:
        for item in videos:
            file_id, name = item["id"], item["name"]
            log.info("Processing Drive video: %s (%s)", name, file_id)
            try:
                local_path = drive.download(file_id, name, Path(temp_dir))
                title = title_engine.generate(local_path)
                log.info("AI selected title: %s", title)

                # Set this BEFORE calling Meta. If a network timeout occurs after
                # Meta accepted the upload, never blindly retry and create a duplicate.
                drive.set_status(file_id, "uploading")
                try:
                    video_id = publisher.publish(local_path, title)
                except Exception:
                    drive.set_status(file_id, "review_required")
                    raise

                drive.set_status(file_id, "published", video_id)
                drive.move_to_published(file_id)
                log.info("Published successfully. Meta video ID: %s", video_id)
            except Exception:
                failures += 1
                log.exception("Failed processing %s. Check Drive appProperties before retry.", name)

    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(main())
