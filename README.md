# fb-auto — Google Drive to Facebook Page

Automatically finds new videos in one Google Drive folder, asks Gemini to understand the video and create one accurate title, then publishes the original video to one Facebook Page.

**The video is not edited, transcoded, trimmed, or re-encoded by this project.** GitHub Actions downloads it temporarily, uploads it to Gemini for title analysis, and then sends the original bytes to Meta.

## Workflow

1. A GitHub Actions schedule scans the configured Drive folder every 10 minutes.
2. New video files are downloaded to the temporary runner.
3. Gemini analyzes the video/audio and returns exactly one title in the video's language.
4. The publisher starts a resumable Meta Page video upload and transfers the file in server-requested chunks.
5. After Meta confirms success, the Drive file is moved into a `Published` subfolder and tagged with its Meta video ID.
6. If an upload result is uncertain (for example, a network timeout), the file is marked `review_required` and is NOT automatically retried. This avoids accidental duplicate publishing.

## Required setup

### 1. Google Drive

- Create a folder, for example `Facebook Auto Upload`.
- Create a Google Cloud service account and enable the Google Drive API for its project.
- Add the service account email as an **Editor** of the new Drive folder.
- Copy the folder ID from its URL. The script creates a `Published` subfolder automatically. Optionally set `DRIVE_PROCESSED_FOLDER_ID` as a repository variable if you want to use an existing folder.

### 2. Meta / Facebook Page

Create a Meta app and obtain a Page access token for the one Page you control. The person who authorizes the token must have the Page's content-creation task. The app/token must have the required approved permissions, including `pages_manage_posts`, `pages_read_engagement`, and `pages_show_list`. Meta may require app review or business verification depending on the app and account.

### 3. GitHub Actions Secrets

In repository **Settings → Secrets and variables → Actions → New repository secret**, add:

| Secret | Value |
|---|---|
| `GOOGLE_SERVICE_ACCOUNT_JSON` | Entire service-account JSON key |
| `DRIVE_FOLDER_ID` | ID of the new Drive folder |
| `FACEBOOK_PAGE_ID` | One target Page ID |
| `FACEBOOK_PAGE_ACCESS_TOKEN` | Page access token |
| `GEMINI_API_KEY` | Gemini API key |

Never commit credentials or tokens to this repository.

## Run and verify

- Open **Actions → Drive to Facebook Page → Run workflow** for a manual first run.
- Check the job logs. A successful upload moves the Drive video to `Published`.
- Scheduled scans run every 10 minutes. GitHub schedule events can be delayed, especially under load.
- Keep the first test to one short, non-sensitive video and verify the Page post manually before leaving the automation running.

## Important operational limits

- Gemini video analysis and Meta publishing both consume API quota and may be subject to account, file-size, duration, and rate limits.
- GitHub-hosted runners have finite disk, execution-time, and network limits. Very large videos may need a different hosting/transfer design.
- Exactly-once publishing cannot be guaranteed across an ambiguous network failure because Meta's video-create endpoint does not provide an idempotency key here. The system deliberately pauses uncertain uploads for human review instead of blindly duplicating them.
- A file marked `review_required` or `uploading` is intentionally skipped. Inspect the Page and Drive metadata before manually resetting its `fb_auto_status` appProperty.
- AI titles are generated from video content; always comply with copyright, privacy, and platform rules.

## Local checks

```bash
python -m pip install -r requirements.txt
python -m unittest discover -s tests -v
```
