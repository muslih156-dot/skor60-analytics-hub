"""
upload_youtube.py
Mengunggah output/daily_short.mp4 ke YouTube Shorts secara otomatis
menggunakan YouTube Data API v3 dan OAuth2 Refresh Token dari environment variables.
"""

import json
import os
from pathlib import Path
from urllib.request import Request, urlopen

from google.auth.transport.requests import Request as GoogleAuthRequest
from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build
from googleapiclient.http import MediaFileUpload

OUTPUT_DIR = Path("output")
VIDEO_PATH = OUTPUT_DIR / "daily_short.mp4"
META_PATH = OUTPUT_DIR / "video_meta.json"
TOKEN_URI = "https://oauth2.googleapis.com/token"
SCOPES = ["https://www.googleapis.com/auth/youtube.upload"]


def _notify_telegram(text: str) -> None:
    token = os.getenv("TELEGRAM_BOT_TOKEN", "").strip()
    chat_id = os.getenv("TELEGRAM_CHAT_ID", "").strip()
    if not token or not chat_id:
        return
    url = f"https://api.telegram.org/bot{token}/sendMessage"
    payload = json.dumps({"chat_id": chat_id, "text": text, "parse_mode": "HTML"}).encode("utf-8")
    req = Request(url, data=payload, headers={"Content-Type": "application/json"})
    try:
        with urlopen(req, timeout=10):
            pass
    except Exception as e:
        print(f"[telegram] gagal kirim notifikasi: {e}")


def upload_short() -> str:
    client_id = os.getenv("YOUTUBE_CLIENT_ID", "").strip()
    client_secret = os.getenv("YOUTUBE_CLIENT_SECRET", "").strip()
    refresh_token = os.getenv("YOUTUBE_REFRESH_TOKEN", "").strip()
    privacy_status = os.getenv("YOUTUBE_PRIVACY_STATUS", "public").strip().lower()

    if not client_id or not client_secret or not refresh_token:
        raise RuntimeError(
            "YOUTUBE_CLIENT_ID, YOUTUBE_CLIENT_SECRET, atau YOUTUBE_REFRESH_TOKEN belum disetel di GitHub Secrets."
        )
    if not VIDEO_PATH.exists() or not META_PATH.exists():
        raise FileNotFoundError("File output/daily_short.mp4 atau output/video_meta.json tidak ditemukan.")

    meta = json.loads(META_PATH.read_text(encoding="utf-8"))

    creds = Credentials(
        token=None,
        refresh_token=refresh_token,
        token_uri=TOKEN_URI,
        client_id=client_id,
        client_secret=client_secret,
        scopes=SCOPES,
    )
    creds.refresh(GoogleAuthRequest())

    youtube = build("youtube", "v3", credentials=creds)

    body = {
        "snippet": {
            "title": meta["title"][:100],
            "description": meta["description"][:5000],
            "tags": meta.get("tags", ["Shorts", "FootballAnalytics"]),
            "categoryId": "17",  # Sports
        },
        "status": {
            "privacyStatus": privacy_status if privacy_status in ("public", "private", "unlisted") else "private",
            "selfDeclaredMadeForKids": False,
        },
    }

    media = MediaFileUpload(str(VIDEO_PATH), mimetype="video/mp4", resumable=True)
    request = youtube.videos().insert(part="snippet,status", body=body, media_body=media)

    response = None
    while response is None:
        status, response = request.next_chunk()
        if status:
            print(f"Upload progress: {int(status.progress() * 100)}%")

    video_id = response.get("id", "")
    video_url = f"https://youtube.com/shorts/{video_id}"
    print(f"Upload berhasil! URL: {video_url}")

    _notify_telegram(
        f"🎬 <b>YouTube Short Harian Berhasil Diunggah!</b>\n\n"
        f"📌 <b>Judul:</b> {meta['title']}\n"
        f"🔒 <b>Status:</b> {body['status']['privacyStatus'].upper()}\n"
        f"🔗 <b>Link:</b> {video_url}"
    )
    return video_url


if __name__ == "__main__":
    upload_short()
