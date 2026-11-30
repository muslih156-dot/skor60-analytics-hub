"""
generate_short.py
Membuat video YouTube Shorts vertikal 9:16 (1080x1920) bergaya dark analytics
untuk TRADING BOLA MENIT 60 secara otomatis dari data muslih156-dot/skor60.
Fitur:
- Tampilan slide modern (gradient dark slate, aksen pola/ikon bola sepak vektor, Win Rate bar, progress indicator).
- Musik latar otomatis: memakai file bgm.mp3 / assets/bgm.mp3 jika ada, atau
  otomatis membuat musik latar ambient synth halus jika belum ada file MP3.
- Judul & hashtag khusus: Trading Bola Menit 60 (#TradingBolaMenit60).
"""

import json
import math
import os
import struct
import subprocess
import wave
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple
from urllib.error import URLError
from urllib.request import Request, urlopen
from zoneinfo import ZoneInfo

from PIL import Image, ImageDraw, ImageFont

WIB_TZ = ZoneInfo("Asia/Jakarta")
WIDTH, HEIGHT = 1080, 1920
OUTPUT_DIR = Path("output")
TOTAL_DURATION = 13

SOURCE_REPO = os.getenv("SKOR60_SOURCE_REPO", "muslih156-dot/skor60").strip()
SOURCE_BRANCH = os.getenv("SKOR60_SOURCE_BRANCH", "main").strip()
PUBLIC_WEB_URL = os.getenv(
    "PUBLIC_WEB_URL", "https://skor60-analytics-app-rf4y3fonqfabdffpnld7cj.streamlit.app"
).strip()
REPORT_MODE = os.getenv("REPORT_MODE", "daily").strip().lower()  # "daily" atau "weekly"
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
    radius: int = 32,
    width: int = 3,
) -> None:
    draw.rounded_rectangle(box, radius=radius, fill=fill, outline=outline, width=width)


def _draw_progress_bar(
    draw: ImageDraw.ImageDraw,
    x1: int,
    y1: int,
    x2: int,
    y2: int,
    pct: float,
    fill_color: str,
) -> None:
    clamped = max(0.0, min(100.0, pct))
    draw.rounded_rectangle((x1, y1, x2, y2), radius=10, fill="#1E293B")
    fill_w = int((x2 - x1) * (clamped / 100.0))
    if fill_w > 12:
        draw.rounded_rectangle((x1, y1, x1 + fill_w, y2), radius=10, fill=fill_color)


def _draw_soccer_ball(
    draw: ImageDraw.ImageDraw,
    cx: int,
    cy: int,
    radius: int,
    ball_fill: str = "#E2E8F0",
    patch_fill: str = "#0F172A",
    outline_color: str = "#34D399",
    line_width: int = 2,
) -> None:
    """Menggambar ikon/pola bola sepak (pentagon tengah + totol-totol luar) secara presisi."""
    draw.ellipse(
        (cx - radius, cy - radius, cx + radius, cy + radius),
        fill=ball_fill,
        outline=outline_color,
        width=line_width,
    )

    # Pentagon tengah
    r_inner = radius * 0.36
    center_poly = []
    for i in range(5):
        angle = math.radians(-90 + i * 72)
        center_poly.append((cx + r_inner * math.cos(angle), cy + r_inner * math.sin(angle)))
    draw.polygon(center_poly, fill=patch_fill)

    # Garis jahitan + totol-totol pentagon di sekeliling tepi bola
    for i in range(5):
        angle = math.radians(-90 + i * 72)
        px = cx + r_inner * math.cos(angle)
        py = cy + r_inner * math.sin(angle)
        ox = cx + radius * 0.86 * math.cos(angle)
        oy = cy + radius * 0.86 * math.sin(angle)
        draw.line([(px, py), (ox, oy)], fill=patch_fill, width=max(1, line_width))

        # Totol patch di tepi bola
        pr = radius * 0.22
        patch_poly = []
        for j in range(5):
            a2 = angle + math.radians(j * 72)
            patch_poly.append((ox + pr * math.cos(a2), oy + pr * math.sin(a2)))
        draw.polygon(patch_poly, fill=patch_fill)

    # Lingkaran luar ulang agar tepi tetap rapi
    draw.ellipse(
        (cx - radius, cy - radius, cx + radius, cy + radius),
        outline=outline_color,
        width=line_width,
    )


def _draw_slide_indicator(draw: ImageDraw.ImageDraw, active_idx: int) -> None:
    """Menampilkan 3 garis progres tipis di bagian bawah slide."""
    bar_w, gap, y = 180, 24, 1790
    total_w = 3 * bar_w + 2 * gap
    start_x = (WIDTH - total_w) // 2
    for i in range(3):
        x1 = start_x + i * (bar_w + gap)
        color = "#10B981" if i == active_idx else "#1E293B"
        draw.rounded_rectangle((x1, y, x1 + bar_w, y + 10), radius=5, fill=color)


def _make_base_canvas(slide_idx: int) -> Tuple[Image.Image, ImageDraw.ImageDraw]:
    img = Image.new("RGB", (WIDTH, HEIGHT), "#070D19")
    draw = ImageDraw.Draw(img)
    # Gradient halus vertikal dari atas ke bawah
    for y in range(0, HEIGHT, 4):
        ratio = y / HEIGHT
        r = int(7 + (17 - 7) * ratio)
        g = int(13 + (24 - 13) * ratio)
        b = int(25 + (39 - 25) * ratio)
        draw.rectangle([(0, y), (WIDTH, y + 4)], fill=(r, g, b))

    # Aksen bola sepak halus (watermark) di latar belakang agar nuansa bola langsung terasa
    _draw_soccer_ball(draw, 950, 170, 175, ball_fill="#0D1628", patch_fill="#16233B", outline_color="#1B2E4B", line_width=3)
    _draw_soccer_ball(draw, 110, 1580, 150, ball_fill="#0D1628", patch_fill="#16233B", outline_color="#1B2E4B", line_width=3)
    _draw_soccer_ball(draw, 960, 1720, 75, ball_fill="#0D1628", patch_fill="#16233B", outline_color="#1B2E4B", line_width=2)

    # Garis aksen emerald di atas
    draw.rectangle([(0, 0), (WIDTH, 16)], fill="#10B981")
    _draw_slide_indicator(draw, slide_idx)
    return img, draw


def render_slides(
    period_label: str,
    daily_stats: Dict[str, Any],
    overall_stats: Dict[str, Any],
    minor_stats: Dict[str, Any],
    major_stats: Dict[str, Any],
    is_weekly: bool = False,
) -> Tuple[Path, Path, Path]:
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    f_eyebrow = _load_font(34, bold=True)
    f_title = _load_font(76, bold=True)
    f_h2 = _load_font(48, bold=True)
    f_big = _load_font(118, bold=True)
    f_med = _load_font(40, bold=True)
    f_body = _load_font(34, bold=False)
    f_small = _load_font(28, bold=False)

    # --- SLIDE 1: HOOK & REKAP HARIAN (0-3s) ---
    img1, d1 = _make_base_canvas(0)
    _draw_rounded_card(d1, (150, 230, 930, 315), fill="#064E3B", outline="#10B981", radius=42)
    _draw_soccer_ball(d1, 210, 272, 24, ball_fill="#F8FAFC", patch_fill="#0F172A", outline_color="#34D399", line_width=2)
    _draw_soccer_ball(d1, 870, 272, 24, ball_fill="#F8FAFC", patch_fill="#0F172A", outline_color="#34D399", line_width=2)
    _draw_centered_text(d1, "TRADING BOLA MENIT 60", 252, f_eyebrow, "#34D399")

    headline_1 = "REKAP MINGGUAN" if is_weekly else "SKOR 0-0 MENIT 60'?"
    headline_2 = "7 HARI TERAKHIR" if is_weekly else "INI REKAP DATANYA"
    wr_label = "WIN RATE MINGGUAN (OVER 0.5)" if is_weekly else "WIN RATE HARIAN (OVER 0.5)"
    _draw_centered_text(d1, headline_1, 410, f_title, "#F8FAFC")
    _draw_centered_text(d1, headline_2, 505, f_title, "#34D399")
    _draw_centered_text(d1, period_label, 625, f_med, "#94A3B8")

    _draw_rounded_card(d1, (90, 750, 990, 1410), fill="#0F172A", outline="#334155", width=4)
    _draw_centered_text(d1, wr_label, 815, f_eyebrow, "#94A3B8")
    wr_color = "#34D399" if daily_stats["win_rate"] >= 55.6 else "#FBBF24"
    _draw_centered_text(d1, f"{daily_stats['win_rate']:.1f}%", 890, f_big, wr_color)
    _draw_progress_bar(d1, 160, 1055, 920, 1078, daily_stats["win_rate"], wr_color)

    _draw_centered_text(
        d1,
        f"Rekor: {daily_stats['wins']} WIN  •  {daily_stats['losses']} LOSE",
        1140,
        f_h2,
        "#F8FAFC",
    )
    _draw_centered_text(
        d1,
        f"Total Sampel: {daily_stats['settled']} Settled",
        1225,
        f_body,
        "#94A3B8",
    )
    net_color = "#34D399" if daily_stats["net_profit"] >= 0 else "#F87171"
    _draw_centered_text(
        d1,
        f"Net: {_fmt_idr(daily_stats['net_profit'])}  (ROI {daily_stats['roi']:.1f}%)",
        1305,
        f_med,
        net_color,
    )

    footer_note = "Cut-Off Mingguan Senin 12:00 WIB  •  #TradingBolaMenit60" if is_weekly else "Cut-Off Harian 12:00 WIB  •  #TradingBolaMenit60"
    _draw_centered_text(d1, footer_note, 1675, f_small, "#64748B")
    s1 = OUTPUT_DIR / "slide_1.png"
    img1.save(s1)

    # --- SLIDE 2: PERBANDINGAN MINOR vs MAJOR (3-9s) + POSTER JPG ---
    img2, d2 = _make_base_canvas(1)
    _draw_soccer_ball(d2, 260, 143, 20, ball_fill="#F8FAFC", patch_fill="#0F172A", outline_color="#34D399", line_width=2)
    _draw_soccer_ball(d2, 820, 143, 20, ball_fill="#F8FAFC", patch_fill="#0F172A", outline_color="#34D399", line_width=2)
    _draw_centered_text(d2, "TRADING BOLA MENIT 60", 125, f_eyebrow, "#34D399")
    _draw_centered_text(d2, "MINOR vs MAJOR", 185, f_title, "#F8FAFC")
    _draw_centered_text(
        d2,
        f"Total Kumulatif: {overall_stats['settled']} Match  •  WR {overall_stats['win_rate']:.2f}%",
        290,
        f_body,
        "#94A3B8",
    )

    # Kartu MINOR (Free)
    _draw_rounded_card(d2, (80, 395, 1000, 955), fill="#0F172A", outline="#3B82F6", width=4)
    d2.text((130, 440), "KATEGORI MINOR  •  GRATIS", font=f_eyebrow, fill="#93C5FD")
    _draw_soccer_ball(d2, 920, 465, 28, ball_fill="#E2E8F0", patch_fill="#1E293B", outline_color="#3B82F6", line_width=2)
    d2.text((130, 505), f"{minor_stats['win_rate']:.2f}% WR", font=f_title, fill="#F8FAFC")
    _draw_progress_bar(d2, 130, 610, 940, 628, minor_stats["win_rate"], "#3B82F6")
    d2.text(
        (130, 665),
        f"Rekor: {minor_stats['wins']}W - {minor_stats['losses']}L  ({minor_stats['settled']} Settled)",
        font=f_body,
        fill="#CBD5E1",
    )
    d2.text(
        (130, 730),
        f"ROI: {minor_stats['roi']:.2f}%  •  Net: {_fmt_idr(minor_stats['net_profit'])}",
        font=f_med,
        fill="#93C5FD",
    )
    d2.text((130, 845), "Data terbuka gratis di web untuk verifikasi publik", font=f_small, fill="#94A3B8")

    # Kartu MAJOR (Member)
    _draw_rounded_card(d2, (80, 1015, 1000, 1575), fill="#0D1F2D", outline="#10B981", width=4)
    d2.text((130, 1060), "KATEGORI MAJOR  •  BERLANGGANAN", font=f_eyebrow, fill="#34D399")
    _draw_soccer_ball(d2, 920, 1085, 28, ball_fill="#F8FAFC", patch_fill="#0F172A", outline_color="#10B981", line_width=2)
    d2.text((130, 1125), f"{major_stats['win_rate']:.2f}% WR", font=f_title, fill="#F8FAFC")
    _draw_progress_bar(d2, 130, 1230, 940, 1248, major_stats["win_rate"], "#10B981")
    d2.text(
        (130, 1285),
        f"Rekor: {major_stats['wins']}W - {major_stats['losses']}L  ({major_stats['settled']} Settled)",
        font=f_body,
        fill="#CBD5E1",
    )
    d2.text(
        (130, 1350),
        f"ROI: {major_stats['roi']:.2f}%  •  Net: {_fmt_idr(major_stats['net_profit'])}",
        font=f_med,
        fill="#34D399",
    )
    d2.text((130, 1465), "Fokus liga utama & pantauan tempo berkala", font=f_small, fill="#94A3B8")

    _draw_centered_text(d2, f"Update: {period_label}  •  #TradingBolaMenit60", 1675, f_small, "#64748B")
    s2 = OUTPUT_DIR / "slide_2.png"
    img2.save(s2)
    img2.save(OUTPUT_DIR / "daily_summary.jpg", "JPEG", quality=92)

    # --- SLIDE 3: CTA & DISCLAIMER (9-13s) ---
    img3, d3 = _make_base_canvas(2)
    _draw_rounded_card(d3, (150, 260, 930, 345), fill="#064E3B", outline="#10B981", radius=42)
    _draw_soccer_ball(d3, 210, 302, 24, ball_fill="#F8FAFC", patch_fill="#0F172A", outline_color="#34D399", line_width=2)
    _draw_soccer_ball(d3, 870, 302, 24, ball_fill="#F8FAFC", patch_fill="#0F172A", outline_color="#34D399", line_width=2)
    _draw_centered_text(d3, "TRADING BOLA MENIT 60", 282, f_eyebrow, "#34D399")

    _draw_centered_text(d3, "CEK DATA MINOR", 440, f_title, "#F8FAFC")
    _draw_centered_text(d3, "100% GRATIS", 535, f_title, "#93C5FD")

    _draw_rounded_card(d3, (90, 700, 990, 1040), fill="#0F172A", outline="#10B981", width=4)
    _draw_centered_text(d3, "Buka Dashboard Web Publik di:", 760, f_med, "#E2E8F0")
    _draw_centered_text(d3, "LINK DESKRIPSI & BIO", 840, f_h2, "#34D399")
    short_url = PUBLIC_WEB_URL.replace("https://", "").replace("http://", "")
    if len(short_url) > 42:
        short_url = short_url[:42] + "..."
    _draw_centered_text(d3, short_url, 935, f_small, "#94A3B8")

    _draw_rounded_card(d3, (90, 1280, 990, 1560), fill="#0F172A", outline="#F59E0B", width=2)
    _draw_centered_text(d3, "DISCLAIMER ANALITIK DATA", 1325, f_small, "#FBBF24")
    _draw_centered_text(d3, "Seluruh metrik bersifat riset statistik olahraga.", 1395, f_small, "#94A3B8")
    _draw_centered_text(d3, "Bukan ajakan taruhan & bukan jaminan hasil.", 1450, f_small, "#94A3B8")

    _draw_centered_text(d3, "#TradingBolaMenit60", 1675, f_med, "#34D399")
    s3 = OUTPUT_DIR / "slide_3.png"
    img3.save(s3)
    return s1, s2, s3


def _find_custom_bgm() -> Optional[Path]:
    """Mencari file musik latar kustom jika user sudah mengunggahnya ke repo."""
    for candidate in [Path("assets/bgm.mp3"), Path("bgm.mp3"), Path("assets/bgm.wav"), Path("bgm.wav")]:
        if candidate.exists():
            return candidate
    return None


def _generate_ambient_bgm(out_wav: Path, duration: int = TOTAL_DURATION) -> Path:
    """
    Membuat musik latar ambient elektronik halus (bebas hak cipta 100%)
    sebagai fallback otomatis jika file bgm.mp3 belum disediakan.
    """
    sample_rate = 44100
    total_samples = sample_rate * duration
    chords = [
        (220.00, 261.63, 329.63, 493.88),
        (174.61, 220.00, 261.63, 329.63),
        (196.00, 246.94, 293.66, 392.00),
        (164.81, 246.94, 293.66, 329.63),
    ]
    chord_len = duration / len(chords)

    frames = bytearray()
    for i in range(total_samples):
        t = i / sample_rate
        chord_idx = min(int(t / chord_len), len(chords) - 1)
        chord_t = t - chord_idx * chord_len
        freqs = chords[chord_idx]

        chord_env = min(1.0, chord_t / 0.25) * min(1.0, max(0.0, (chord_len - chord_t) / 0.25))
        beat_phase = (t * (110.0 / 60.0)) % 1.0
        pulse = 0.65 + 0.35 * math.exp(-beat_phase * 5.0)

        pad = sum(math.sin(2.0 * math.pi * f * t) for f in freqs) / len(freqs)
        sub = 0.45 * math.sin(2.0 * math.pi * (freqs[0] * 0.5) * t)

        fade_in = min(1.0, t / 0.8)
        fade_out = min(1.0, max(0.0, (duration - t) / 2.0))
        val = (0.55 * pad + 0.45 * sub) * chord_env * pulse * fade_in * fade_out

        sample_l = max(-32767, min(32767, int(val * 9000)))
        sample_r = max(-32767, min(32767, int(val * 8600)))
        frames += struct.pack("<hh", sample_l, sample_r)

    with wave.open(str(out_wav), "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(sample_rate)
        wf.writeframes(bytes(frames))
    return out_wav


def build_video_ffmpeg(s1: Path, s2: Path, s3: Path, out_mp4: Path) -> None:
    """Menggabungkan 3 slide PNG + musik latar menjadi video 13 detik (3s + 6s + 4s)."""
    list_file = OUTPUT_DIR / "slides.txt"
    list_file.write_text(
        f"file '{s1.name}'\n"
        "duration 3\n"
        f"file '{s2.name}'\n"
        "duration 6\n"
        f"file '{s3.name}'\n"
        "duration 4\n"
        f"file '{s3.name}'\n",
        encoding="utf-8",
    )

    custom_bgm = _find_custom_bgm()
    if custom_bgm is not None:
        audio_input = ["-stream_loop", "-1", "-i", str(custom_bgm)]
        audio_filter = "volume=0.35,afade=t=in:st=0:d=0.8,afade=t=out:st=11:d=2"
        print(f"Menggunakan musik latar kustom: {custom_bgm}")
    else:
        auto_bgm = _generate_ambient_bgm(OUTPUT_DIR / "auto_bgm.wav", duration=TOTAL_DURATION)
        audio_input = ["-i", str(auto_bgm)]
        audio_filter = "volume=0.85"
        print("Menggunakan musik latar ambient bawaan (auto_bgm.wav)")

    cmd = [
        "ffmpeg",
        "-y",
        "-f", "concat",
        "-safe", "0",
        "-i", str(list_file),
        *audio_input,
        "-vf", "fps=30,format=yuv420p",
        "-af", audio_filter,
        "-c:v", "libx264",
        "-preset", "ultrafast",
        "-tune", "stillimage",
        "-crf", "23",
        "-c:a", "aac",
        "-b:a", "128k",
        "-t", str(TOTAL_DURATION),
        "-movflags", "+faststart",
        str(out_mp4),
    ]
    subprocess.run(cmd, check=True)


def main() -> None:
    now_wib = datetime.now(WIB_TZ)
    is_weekly = REPORT_MODE == "weekly"
    matches = _fetch_matches()

    if is_weekly:
        end_date = now_wib.date() - timedelta(days=1)
        start_date = end_date - timedelta(days=6)
        valid_days = {(start_date + timedelta(days=i)).isoformat() for i in range(7)}
        period_matches = [m for m in matches if str(m.get("trading_day") or "") in valid_days]
        active_period = period_matches if period_matches else matches[:50]
        period_label = f"{start_date.isoformat()} s/d {end_date.isoformat()}"
        report_tag = f"Mingguan {start_date.isoformat()} s/d {end_date.isoformat()}"
        title_str = f"Trading Bola Menit 60 | Rekap Mingguan {end_date.isoformat()} (WR {{wr:.1f}}%) #TradingBolaMenit60"
        summary_heading = "Ringkasan Mingguan (7 Hari, Cut-Off Senin 12:00 WIB):"
    else:
        closed_day = (now_wib.date() - timedelta(days=1)).isoformat()
        period_matches = [m for m in matches if str(m.get("trading_day") or "") == closed_day]
        active_period = period_matches if period_matches else matches[:20]
        period_label = f"Trading Day {closed_day}"
        report_tag = closed_day
        title_str = f"Trading Bola Menit 60 | Rekap {closed_day} (WR {{wr:.1f}}%) #TradingBolaMenit60"
        summary_heading = "Ringkasan Harian (Cut-Off 12:00 WIB):"

    period_stats = _summarize(active_period)
    overall_stats = _summarize(matches)
    minor_stats = _summarize([m for m in matches if _normalize_tier(m) == "MINOR"])
    major_stats = _summarize([m for m in matches if _normalize_tier(m) == "MAJOR"])

    s1, s2, s3 = render_slides(
        period_label, period_stats, overall_stats, minor_stats, major_stats, is_weekly=is_weekly
    )

    out_mp4 = OUTPUT_DIR / "daily_short.mp4"
    build_video_ffmpeg(s1, s2, s3, out_mp4)

    meta = {
        "title": title_str.format(wr=period_stats["win_rate"]),
        "description": (
            f"Trading Bola Menit 60 — Rekap otomatis pertandingan skor 0-0 pada menit 60'-66' ({period_label}).\n\n"
            f"{summary_heading}\n"
            f"- Rekor: {period_stats['wins']}W - {period_stats['losses']}L (Win Rate {period_stats['win_rate']:.1f}%)\n"
            f"- Net & ROI: {_fmt_idr(period_stats['net_profit'])} ({period_stats['roi']:.1f}%)\n\n"
            f"Performa Kumulatif:\n"
            f"- MINOR (Gratis): {minor_stats['win_rate']:.2f}% WR ({minor_stats['settled']} settled)\n"
            f"- MAJOR (Berlangganan): {major_stats['win_rate']:.2f}% WR ({major_stats['settled']} settled)\n\n"
            f"Cek data kategori MINOR secara gratis di web:\n{PUBLIC_WEB_URL}\n\n"
            f"Disclaimer: Seluruh data bersifat riset statistik & analitik olahraga, bukan ajakan taruhan.\n"
            f"#TradingBolaMenit60"
        ),
        "tags": ["TradingBolaMenit60", "Trading Bola Menit 60"],
        "trading_day": report_tag,
    }
    (OUTPUT_DIR / "video_meta.json").write_text(json.dumps(meta, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"OK: Generated {out_mp4} ({REPORT_MODE}) and output/daily_summary.jpg")


if __name__ == "__main__":
    main()
