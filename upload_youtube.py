"""
upload_youtube.py
1. Mengunggah output/daily_short.mp4 ke YouTube Shorts secara otomatis
   menggunakan YouTube Data API v3 dan OAuth2 Refresh Token.
2. Mengirim paket siap posting Instagram (Poster JPG untuk Feed/Story +
   Video MP4 untuk Reels + Caption #TradingBolaMenit60) otomatis ke Telegram.
"""

import json
import os
from pathlib import Path
from typing import Optional

import requests
from google.auth.transport.requests import Request as GoogleAuthRequest
from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build
from googleapiclient.http import MediaFileUpload

OUTPUT_DIR = Path("output")
VIDEO_PATH = OUTPUT_DIR / "daily_short.mp4"
POSTER_PATH = OUTPUT_DIR / "daily_summary.jpg"
META_PATH = OUTPUT_DIR / "video_meta.json"
TOKEN_URI = "https://oauth2.googleapis.com/token"
SCOPES = ["https://www.googleapis.com/auth/youtube.upload"]


def _get_telegram_creds() -> tuple[str, str]:
    return (
        os.getenv("TELEGRAM_BOT_TOKEN", "").strip(),
        os.getenv("TELEGRAM_CHAT_ID", "").strip(),
    )


def _notify_telegram_text(text: str) -> None:
    token, chat_id = _get_telegram_creds()
    if not token or not chat_id:
        print("[telegram] TELEGRAM_BOT_TOKEN / TELEGRAM_CHAT_ID belum disetel.")
        return
    url = f"https://api.telegram.org/bot{token}/sendMessage"
    try:
        resp = requests.post(
            url,
            json={"chat_id": chat_id, "text": text, "parse_mode": "HTML"},
            timeout=15,
        )
        if resp.status_code != 200:
            print(f"[telegram] gagal kirim teks: {resp.text}")
    except Exception as e:
        print(f"[telegram] error kirim teks: {e}")


def _send_telegram_photo(photo_path: Path, caption: str) -> None:
    token, chat_id = _get_telegram_creds()
    if not token or not chat_id or not photo_path.exists():
        return
    url = f"https://api.telegram.org/bot{token}/sendPhoto"
    try:
        with open(photo_path, "rb") as f:
            resp = requests.post(
                url,
                data={"chat_id": chat_id, "caption": caption[:1024]},
                files={"photo": f},
                timeout=30,
            )
        if resp.status_code == 200:
            print("[telegram] Poster JPG (IG Feed/Story) berhasil dikirim.")
        else:
            print(f"[telegram] gagal kirim poster JPG: {resp.text}")
    except Exception as e:
        print(f"[telegram] error kirim poster JPG: {e}")


def _send_telegram_video(video_path: Path, caption: str) -> None:
    token, chat_id = _get_telegram_creds()
    if not token or not chat_id or not video_path.exists():
        return
    url = f"https://api.telegram.org/bot{token}/sendVideo"
    try:
        with open(video_path, "rb") as f:
            resp = requests.post(
                url,
                data={
                    "chat_id": chat_id,
                    "caption": caption[:1024],
                    "supports_streaming": "true",
                },
                files={"video": f},
                timeout=60,
            )
        if resp.status_code == 200:
            print("[telegram] Video MP4 (IG Reels) berhasil dikirim.")
        else:
            print(f"[telegram] gagal kirim video MP4: {resp.text}")
    except Exception as e:
        print(f"[telegram] error kirim video MP4: {e}")


def send_ig_pack_to_telegram(meta: dict, youtube_url: Optional[str] = None) -> None:
    """Mengirim poster JPG + video MP4 + caption siap copas untuk IG ke Telegram."""
    trading_day = meta.get("trading_day", "-")
    ig_caption = (
        f"📸 SIAP POSTING IG (Feed / Story / Reels) — {trading_day}\n\n"
        f"{meta.get('description', '').strip()}"
    )
    if youtube_url:
        ig_caption = f"🎬 YouTube Shorts: {youtube_url}\n\n" + ig_caption

    _send_telegram_photo(
        POSTER_PATH,
        caption=f"🖼️ POSTER IG FEED / STORY ({trading_day})\n\n#TradingBolaMenit60",
    )
    _send_telegram_video(
        VIDEO_PATH,
        caption=ig_caption,
    )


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
            "tags": meta.get("tags", ["TradingBolaMenit60"]),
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

    _notify_telegram_text(
        f"🎬 <b>YouTube Short Harian Berhasil Diunggah!</b>\n\n"
        f"📌 <b>Judul:</b> {meta['title']}\n"
        f"🔒 <b>Status:</b> {body['status']['privacyStatus'].upper()}\n"
        f"🔗 <b>Link:</b> {video_url}"
    )

    # Kirim paket siap posting IG (Poster JPG + Video MP4 + Caption) ke Telegram
    send_ig_pack_to_telegram(meta, youtube_url=video_url)
    return video_url


if __name__ == "__main__":
    upload_short()
