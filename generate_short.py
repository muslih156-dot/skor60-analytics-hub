"""
generate_short.py
Membuat video YouTube Shorts vertikal 9:16 (1080x1920) bergaya dark analytics
secara otomatis dari data muslih156-dot/skor60 (cut-off 12:00 WIB).
Output:
- output/daily_short.mp4 (Video Shorts 13 detik siap upload)
- output/daily_summary.jpg (Poster ringkasan harian untuk IG/Telegram)
- output/video_meta.json (Judul, deskripsi, dan tags untuk YouTube)
"""

import json
import os
import subprocess
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple
from urllib.error import URLError
from urllib.request import Request, urlopen
from zoneinfo import ZoneInfo

from PIL import Image, ImageDraw, ImageFont

WIB_TZ = ZoneInfo("Asia/Jakarta")
WIDTH, HEIGHT = 1080, 1920
OUTPUT_DIR = Path("output")

SOURCE_REPO = os.getenv("SKOR60_SOURCE_REPO", "muslih156-dot/skor60").strip()
SOURCE_BRANCH = os.getenv("SKOR60_SOURCE_BRANCH", "main").strip()
PUBLIC_WEB_URL = os.getenv(
    "PUBLIC_WEB_URL", "https://skor60-analytics-app.streamlit.app"
).strip()
DEFAULT_STAKE = int(os.getenv("DEFAULT_STAKE_IDR", "50000"))
REF_ODDS = float(os.getenv("REFERENCE_ODDS", "1.80"))


def _fmt_idr(amount: int) -> str:
    sign = "-" if amount < 0 else ""
    return f"{sign}Rp{abs(int(amount)):,}".replace(",", ".")


def _load_font(size: int, bold: bool = False) -> ImageFont.FreeTypeFont:
    candidates = (
        [
            "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
            "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
            "arialbd.ttf",
        ]
        if bold
        else [
            "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
            "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf",
            "arial.ttf",
        ]
    )
    for path in candidates:
        if os.path.exists(path):
            try:
                return ImageFont.truetype(path, size=size)
            except Exception:
                continue
    return ImageFont.load_default()


def _fetch_matches() -> List[Dict[str, Any]]:
    urls = [
        f"https://raw.githubusercontent.com/{SOURCE_REPO}/{SOURCE_BRANCH}/data/matches.json",
        f"https://raw.githubusercontent.com/{SOURCE_REPO}/{SOURCE_BRANCH}/data/public_matches.json",
    ]
    for url in urls:
        req = Request(url, headers={"User-Agent": "Skor60ShortsBot/1.0"})
        try:
            with urlopen(req, timeout=10) as resp:
                payload = json.loads(resp.read().decode("utf-8"))
                if isinstance(payload, dict) and isinstance(payload.get("matches"), list):
                    return payload["matches"]
                if isinstance(payload, list):
                    return payload
        except (URLError, TimeoutError, ValueError, OSError):
            continue

    # Fallback lokal jika offline / testing
    for local_p in [Path("data/public_matches.json"), Path("data/public_matches.sample.json")]:
        if local_p.exists():
            payload = json.loads(local_p.read_text(encoding="utf-8"))
            if isinstance(payload, dict) and isinstance(payload.get("matches"), list):
                return payload["matches"]
    return []


def _normalize_tier(rec: Dict[str, Any]) -> str:
    explicit = str(rec.get("tier") or rec.get("league_category") or "").strip().upper()
    if explicit in ("MAJOR", "MINOR"):
        return explicit
    return "MAJOR" if bool(rec.get("is_major")) else "MINOR"


def _normalize_profit(rec: Dict[str, Any], res: str) -> int:
    if rec.get("profit_idr") is not None:
        return int(rec["profit_idr"])
    if rec.get("odds_entry") is not None and rec.get("actual_profit") is not None:
        return int(rec["actual_profit"])
    if rec.get("simulated_profit") is not None:
        return int(rec["simulated_profit"])
    if res == "WIN":
        odds = float(rec.get("odds") or rec.get("odds_entry") or REF_ODDS)
        return int(round(DEFAULT_STAKE * (odds - 1.0)))
    if res == "LOSE":
        return -DEFAULT_STAKE
    return 0


def _summarize(records: List[Dict[str, Any]]) -> Dict[str, Any]:
    wins = losses = pending = 0
    net_profit = 0
    for r in records:
        res = str(r.get("result") or "PENDING").upper()
        if res == "WIN":
            wins += 1
            net_profit += _normalize_profit(r, res)
        elif res == "LOSE":
            losses += 1
            net_profit += _normalize_profit(r, res)
        elif res == "PENDING":
            pending += 1
    settled = wins + losses
    wr = (wins / settled * 100.0) if settled > 0 else 0.0
    stake_total = settled * DEFAULT_STAKE
    roi = (net_profit / stake_total * 100.0) if stake_total > 0 else 0.0
    return {
        "total": len(records),
        "settled": settled,
        "wins": wins,
        "losses": losses,
        "pending": pending,
        "win_rate": wr,
        "net_profit": net_profit,
        "roi": roi,
    }


def _draw_centered_text(draw: ImageDraw.ImageDraw, text: str, y: int, font: Any, fill: str) -> None:
    bbox = draw.textbbox((0, 0), text, font=font)
    w = bbox[2] - bbox[0]
    draw.text(((WIDTH - w) // 2, y), text, font=font, fill=fill)


def _draw_rounded_card(
    draw: ImageDraw.ImageDraw,
    box: Tuple[int, int, int, int],
    fill: str = "#111827",
    outline: str = "#1F2937",
    radius: int = 28,
    width: int = 3,
) -> None:
    draw.rounded_rectangle(box, radius=radius, fill=fill, outline=outline, width=width)


def _make_base_canvas() -> Tuple[Image.Image, ImageDraw.ImageDraw]:
    img = Image.new("RGB", (WIDTH, HEIGHT), "#0B1120")
    draw = ImageDraw.Draw(img)
    # Garis aksen tipis di bagian atas
    draw.rectangle([(0, 0), (WIDTH, 14)], fill="#10B981")
    return img, draw


def render_slides(
    period_label: str,
    daily_stats: Dict[str, Any],
    overall_stats: Dict[str, Any],
    minor_stats: Dict[str, Any],
    major_stats: Dict[str, Any],
) -> Tuple[Path, Path, Path]:
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    f_eyebrow = _load_font(34, bold=True)
    f_title = _load_font(74, bold=True)
    f_h2 = _load_font(50, bold=True)
    f_big = _load_font(108, bold=True)
    f_med = _load_font(42, bold=True)
    f_body = _load_font(34, bold=False)
    f_small = _load_font(28, bold=False)

    # --- SLIDE 1: HOOK (0-3s) ---
    img1, d1 = _make_base_canvas()
    _draw_rounded_card(d1, (220, 320, 860, 405), fill="#064E3B", outline="#10B981", radius=40)
    _draw_centered_text(d1, "60'-66' (0-0) ANALYTICS HUB", 342, f_eyebrow, "#34D399")
    _draw_centered_text(d1, "REKAP DATA", 500, f_title, "#F8FAFC")
    _draw_centered_text(d1, "LATE-GOAL HARIAN", 595, f_title, "#34D399")
    _draw_centered_text(d1, period_label, 725, f_med, "#94A3B8")

    _draw_rounded_card(d1, (100, 860, 980, 1340), fill="#111827", outline="#334155")
    _draw_centered_text(d1, "WIN RATE HARIAN", 920, f_eyebrow, "#94A3B8")
    _draw_centered_text(d1, f"{daily_stats['win_rate']:.1f}%", 990, f_big, "#34D399")
    _draw_centered_text(
        d1,
        f"Rekor: {daily_stats['wins']}W - {daily_stats['losses']}L  |  Total: {daily_stats['settled']} Settled",
        1150,
        f_body,
        "#E2E8F0",
    )
    _draw_centered_text(
        d1,
        f"Net: {_fmt_idr(daily_stats['net_profit'])} (ROI {daily_stats['roi']:.1f}%)",
        1220,
        f_med,
        "#FBBF24",
    )
    _draw_centered_text(d1, "Cut-Off Harian 12:00 WIB", 1680, f_small, "#64748B")
    s1 = OUTPUT_DIR / "slide_1.png"
    img1.save(s1)

    # --- SLIDE 2: PERBANDINGAN MINOR vs MAJOR (3-9s) + POSTER JPG ---
    img2, d2 = _make_base_canvas()
    _draw_centered_text(d2, "PERFORMA KUMULATIF", 150, f_eyebrow, "#34D399")
    _draw_centered_text(d2, "MINOR vs MAJOR", 210, f_title, "#F8FAFC")
    _draw_centered_text(
        d2,
        f"Total Sampel: {overall_stats['settled']} Settled  |  WR {overall_stats['win_rate']:.2f}%",
        315,
        f_body,
        "#94A3B8",
    )

    # Kartu MINOR (Free)
    _draw_rounded_card(d2, (80, 430, 1000, 940), fill="#111827", outline="#3B82F6", width=4)
    d2.text((130, 475), "MINOR  •  FREE ACCESS", font=f_eyebrow, fill="#93C5FD")
    d2.text((130, 545), f"{minor_stats['win_rate']:.2f}% WR", font=f_title, fill="#F8FAFC")
    d2.text(
        (130, 655),
        f"Rekor: {minor_stats['wins']}W - {minor_stats['losses']}L ({minor_stats['settled']} Match)",
        font=f_body,
        fill="#CBD5E1",
    )
    d2.text(
        (130, 720),
        f"ROI: {minor_stats['roi']:.2f}%  |  Net: {_fmt_idr(minor_stats['net_profit'])}",
        font=f_med,
        fill="#93C5FD",
    )
    d2.text((130, 825), "Terbuka gratis untuk verifikasi data publik", font=f_small, fill="#94A3B8")

    # Kartu MAJOR (Member)
    _draw_rounded_card(d2, (80, 1000, 1000, 1520), fill="#131E33", outline="#10B981", width=4)
    d2.text((130, 1045), "MAJOR  •  MEMBER ACCESS", font=f_eyebrow, fill="#34D399")
    d2.text((130, 1115), f"{major_stats['win_rate']:.2f}% WR", font=f_title, fill="#F8FAFC")
    d2.text(
        (130, 1225),
        f"Rekor: {major_stats['wins']}W - {major_stats['losses']}L ({major_stats['settled']} Match)",
        font=f_body,
        fill="#CBD5E1",
    )
    d2.text(
        (130, 1290),
        f"ROI: {major_stats['roi']:.2f}%  |  Net: {_fmt_idr(major_stats['net_profit'])}",
        font=f_med,
        fill="#34D399",
    )
    d2.text((130, 1395), "Fokus liga utama & pantauan tempo berkala", font=f_small, fill="#94A3B8")

    _draw_centered_text(d2, f"Update: {period_label}", 1660, f_small, "#64748B")
    s2 = OUTPUT_DIR / "slide_2.png"
    img2.save(s2)
    # Simpan juga sebagai JPG untuk IG / Telegram
    img2.save(OUTPUT_DIR / "daily_summary.jpg", "JPEG", quality=92)

    # --- SLIDE 3: CTA & DISCLAIMER (9-13s) ---
    img3, d3 = _make_base_canvas()
    _draw_centered_text(d3, "CEK DATA LENGKAPNYA", 420, f_eyebrow, "#34D399")
    _draw_centered_text(d3, "KATEGORI MINOR", 490, f_title, "#F8FAFC")
    _draw_centered_text(d3, "100% GRATIS", 585, f_title, "#93C5FD")

    _draw_rounded_card(d3, (90, 740, 990, 1050), fill="#111827", outline="#10B981", width=4)
    _draw_centered_text(d3, "Link Web Analitik ada di", 805, f_med, "#E2E8F0")
    _draw_centered_text(d3, "DESKRIPSI & BIO CHANNEL", 880, f_h2, "#34D399")
    _draw_centered_text(d3, PUBLIC_WEB_URL.replace("https://", ""), 965, f_small, "#94A3B8")

    _draw_rounded_card(d3, (90, 1320, 990, 1580), fill="#0F172A", outline="#F59E0B", width=2)
    _draw_centered_text(d3, "DISCLAIMER ANALITIK DATA", 1360, f_small, "#FBBF24")
    _draw_centered_text(d3, "Seluruh metrik bersifat riset statistik olahraga.", 1425, f_small, "#94A3B8")
    _draw_centered_text(d3, "Bukan ajakan taruhan & bukan jaminan hasil.", 1475, f_small, "#94A3B8")

    s3 = OUTPUT_DIR / "slide_3.png"
    img3.save(s3)
    return s1, s2, s3


def build_video_ffmpeg(s1: Path, s2: Path, s3: Path, out_mp4: Path) -> None:
    """Menggabungkan 3 slide PNG menjadi video 13 detik (3s + 6s + 4s) dengan audio hening."""
    cmd = [
        "ffmpeg",
        "-y",
        "-loop", "1", "-t", "3", "-i", str(s1),
        "-loop", "1", "-t", "6", "-i", str(s2),
        "-loop", "1", "-t", "4", "-i", str(s3),
        "-f", "lavfi", "-t", "13", "-i", "anullsrc=channel_layout=stereo:sample_rate=44100",
        "-filter_complex",
        "[0:v]fps=30,format=yuv420p[v0];"
        "[1:v]fps=30,format=yuv420p[v1];"
        "[2:v]fps=30,format=yuv420p[v2];"
        "[v0][v1][v2]concat=n=3:v=1:a=0[v]",
        "-map", "[v]",
        "-map", "3:a",
        "-c:v", "libx264",
        "-preset", "fast",
        "-crf", "23",
        "-c:a", "aac",
        "-shortest",
        "-movflags", "+faststart",
        str(out_mp4),
    ]
    subprocess.run(cmd, check=True)


def main() -> None:
    now_wib = datetime.now(WIB_TZ)
    closed_day = (now_wib.date() - timedelta(days=1)).isoformat()

    matches = _fetch_matches()
    daily_matches = [m for m in matches if str(m.get("trading_day") or "") == closed_day]
    # Jika hari kemarin kosong (misal saat testing awal), gunakan semua data untuk preview harian
    active_daily = daily_matches if daily_matches else matches[:20]

    daily_stats = _summarize(active_daily)
    overall_stats = _summarize(matches)
    minor_stats = _summarize([m for m in matches if _normalize_tier(m) == "MINOR"])
    major_stats = _summarize([m for m in matches if _normalize_tier(m) == "MAJOR"])

    period_label = f"Trading Day {closed_day}"
    s1, s2, s3 = render_slides(period_label, daily_stats, overall_stats, minor_stats, major_stats)

    out_mp4 = OUTPUT_DIR / "daily_short.mp4"
    build_video_ffmpeg(s1, s2, s3, out_mp4)

    meta = {
        "title": f"Rekap Data Menit 60' (0-0) {closed_day} | WR {daily_stats['win_rate']:.1f}% #Shorts",
        "description": (
            f"Rekap statistik otomatis pertandingan imbang 0-0 pada menit 60'-66' ({period_label}, Cut-Off 12:00 WIB).\n\n"
            f"Ringkasan Harian:\n"
            f"- Rekor: {daily_stats['wins']}W - {daily_stats['losses']}L (Win Rate {daily_stats['win_rate']:.1f}%)\n"
            f"- ROI: {daily_stats['roi']:.1f}%\n\n"
            f"Performa Kumulatif:\n"
            f"- MINOR (Gratis): {minor_stats['win_rate']:.2f}% WR ({minor_stats['settled']} settled)\n"
            f"- MAJOR (Member): {major_stats['win_rate']:.2f}% WR ({major_stats['settled']} settled)\n\n"
            f"Cek data kategori MINOR secara gratis di web:\n{PUBLIC_WEB_URL}\n\n"
            f"Disclaimer: Seluruh data bersifat riset statistik & analitik olahraga, bukan ajakan taruhan.\n"
            f"#Shorts #FootballAnalytics #StatistikBola #DataBola #LateGoal"
        ),
        "tags": ["Shorts", "FootballAnalytics", "StatistikBola", "DataBola", "LateGoal", "AnalisisBola"],
        "trading_day": closed_day,
    }
    (OUTPUT_DIR / "video_meta.json").write_text(json.dumps(meta, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"OK: Generated {out_mp4} and output/daily_summary.jpg")


if __name__ == "__main__":
    main()
