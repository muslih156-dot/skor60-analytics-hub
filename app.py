from typing import Any, Dict, List
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from data_public import load_public_dataset
from metrics import summarize_segment

st.set_page_config(
    page_title="Late-Goal 60' (0-0) Analytics Hub",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="collapsed",
)

st.markdown(
    """
    <style>
    @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&display=swap');

    html, body, [data-testid="stAppViewContainer"] {
        font-family: 'Inter', -apple-system, BlinkMacSystemFont, sans-serif;
        background-color: #0B1120;
        color: #E2E8F0;
    }

    [data-testid="stHeader"] {
        background: rgba(11, 17, 32, 0.85);
        border-bottom: 1px solid rgba(148, 163, 184, 0.12);
    }

    [data-testid="stMainBlockContainer"] {
        max-width: 1280px;
        padding-top: 1.5rem;
        padding-bottom: 3rem;
    }

    .tabular-num {
        font-variant-numeric: tabular-nums lining-nums;
    }

    .topbar-shell {
        background: linear-gradient(180deg, #111827 0%, #0D1424 100%);
        border: 1px solid rgba(148, 163, 184, 0.16);
        border-radius: 16px;
        padding: 24px 28px;
        margin-bottom: 20px;
    }

    .eyebrow-tag {
        display: inline-flex;
        align-items: center;
        gap: 8px;
        font-size: 11px;
        font-weight: 700;
        letter-spacing: 0.08em;
        text-transform: uppercase;
        color: #34D399;
        background: rgba(16, 185, 129, 0.10);
        border: 1px solid rgba(16, 185, 129, 0.28);
        padding: 5px 12px;
        border-radius: 999px;
        margin-bottom: 12px;
    }

    .hero-title {
        font-size: 30px;
        font-weight: 800;
        letter-spacing: -0.025em;
        color: #F8FAFC;
        line-height: 1.2;
        margin: 0 0 8px 0;
    }

    .hero-subtitle {
        font-size: 14.5px;
        color: #94A3B8;
        line-height: 1.6;
        margin: 0;
        max-width: 820px;
    }

    .meta-strip {
        margin-top: 16px;
        padding-top: 14px;
        border-top: 1px solid rgba(148, 163, 184, 0.12);
        display: flex;
        flex-wrap: wrap;
        gap: 18px;
        font-size: 12.5px;
        color: #CBD5E1;
        font-variant-numeric: tabular-nums;
    }

    .kpi-card {
        background: #111827;
        border: 1px solid rgba(148, 163, 184, 0.16);
        border-radius: 14px;
        padding: 18px 20px;
        height: 100%;
    }

    .kpi-label {
        font-size: 11.5px;
        font-weight: 600;
        letter-spacing: 0.06em;
        text-transform: uppercase;
        color: #94A3B8;
        margin-bottom: 8px;
    }

    .kpi-val {
        font-size: 24px;
        font-weight: 800;
        letter-spacing: -0.02em;
        color: #F8FAFC;
        font-variant-numeric: tabular-nums;
        margin-bottom: 6px;
    }

    .kpi-sub {
        font-size: 12px;
        color: #94A3B8;
        font-variant-numeric: tabular-nums;
    }

    .tier-card {
        background: #111827;
        border: 1px solid rgba(148, 163, 184, 0.16);
        border-radius: 16px;
        padding: 22px 24px;
        height: 100%;
    }

    .tier-card-pro {
        background: linear-gradient(180deg, #131E33 0%, #111827 100%);
        border: 1px solid rgba(52, 211, 153, 0.45);
        border-radius: 16px;
        padding: 22px 24px;
        height: 100%;
    }

    .tier-badge-free {
        display: inline-block;
        font-size: 11px;
        font-weight: 700;
        letter-spacing: 0.06em;
        text-transform: uppercase;
        color: #93C5FD;
        background: rgba(59, 130, 246, 0.14);
        border: 1px solid rgba(59, 130, 246, 0.30);
        padding: 4px 10px;
        border-radius: 999px;
        margin-bottom: 10px;
    }

    .tier-badge-pro {
        display: inline-block;
        font-size: 11px;
        font-weight: 700;
        letter-spacing: 0.06em;
        text-transform: uppercase;
        color: #34D399;
        background: rgba(16, 185, 129, 0.14);
        border: 1px solid rgba(16, 185, 129, 0.35);
        padding: 4px 10px;
        border-radius: 999px;
        margin-bottom: 10px;
    }

    .tier-title {
        font-size: 19px;
        font-weight: 700;
        color: #F8FAFC;
        margin: 0 0 6px 0;
    }

    .tier-desc {
        font-size: 13px;
        color: #94A3B8;
        margin: 0 0 14px 0;
        line-height: 1.5;
    }

    .tier-list {
        margin: 0 0 16px 0;
        padding-left: 18px;
        font-size: 13px;
        color: #CBD5E1;
        line-height: 1.7;
    }

    .disclaimer-box {
        background: rgba(17, 24, 39, 0.75);
        border: 1px solid rgba(148, 163, 184, 0.16);
        border-left: 3px solid #F59E0B;
        border-radius: 12px;
        padding: 14px 18px;
        font-size: 12.5px;
        color: #94A3B8;
        line-height: 1.6;
        margin-top: 24px;
    }

    .tier-cta-btn {
        display: inline-block;
        margin-top: 4px;
        padding: 9px 16px;
        border-radius: 10px;
        font-size: 12.5px;
        font-weight: 700;
        text-decoration: none !important;
        transition: opacity 0.15s ease;
    }

    .tier-cta-btn:hover {
        opacity: 0.9;
    }

    .tier-cta-free {
        background: rgba(59, 130, 246, 0.16);
        color: #93C5FD !important;
        border: 1px solid rgba(59, 130, 246, 0.35);
    }

    .tier-cta-pro {
        background: #10B981;
        color: #062016 !important;
        border: 1px solid #34D399;
    }

    .tier-subnote {
        margin-top: 10px;
        font-size: 11.5px;
        color: #94A3B8;
        line-height: 1.45;
    }
    </style>
    """,
    unsafe_allow_html=True,
)




def _get_contact_handle() -> str:
    try:
        if "MAJOR_CONTACT_URL" in st.secrets and str(st.secrets["MAJOR_CONTACT_URL"]).strip():
            return str(st.secrets["MAJOR_CONTACT_URL"]).strip()
        if "MAJOR_CONTACT_HANDLE" in st.secrets and str(st.secrets["MAJOR_CONTACT_HANDLE"]).strip():
            raw = str(st.secrets["MAJOR_CONTACT_HANDLE"]).strip().lstrip("@")
            return f"https://t.me/{raw}"
    except Exception:
        pass
    import os
    env_url = (os.getenv("MAJOR_CONTACT_URL") or "").strip()
    if env_url:
        return env_url
    env_handle = (os.getenv("MAJOR_CONTACT_HANDLE") or "").strip().lstrip("@")
    if env_handle:
        return f"https://t.me/{env_handle}"
    return "https://t.me/"



def _get_major_plans_text() -> str:
    try:
        if "MAJOR_PLANS_TEXT" in st.secrets and str(st.secrets["MAJOR_PLANS_TEXT"]).strip():
            return str(st.secrets["MAJOR_PLANS_TEXT"]).strip()
    except Exception:
        pass
    import os
    env_plans = (os.getenv("MAJOR_PLANS_TEXT") or "").strip()
    return env_plans or "7 Hari • 30 Hari (hubungi admin untuk rincian paket)"


def _get_major_payment_text() -> str:
    try:
        if "MAJOR_PAYMENT_INFO" in st.secrets and str(st.secrets["MAJOR_PAYMENT_INFO"]).strip():
            return str(st.secrets["MAJOR_PAYMENT_INFO"]).strip()
    except Exception:
        pass
    import os
    env_pay = (os.getenv("MAJOR_PAYMENT_INFO") or "").strip()
    return env_pay or "Transfer Bank / E-Wallet • Kirim bukti konfirmasi ke admin"



def _get_major_access_code() -> str:
    try:
        if "MAJOR_ACCESS_CODE" in st.secrets and str(st.secrets["MAJOR_ACCESS_CODE"]).strip():
            return str(st.secrets["MAJOR_ACCESS_CODE"]).strip()
    except Exception:
        pass
    import os
    return (os.getenv("MAJOR_ACCESS_CODE") or "").strip()

def fmt_idr(amount: int) -> str:
    sign = "-" if amount < 0 else ""
    return f"{sign}Rp{abs(int(amount)):,}".replace(",", ".")


def main() -> None:
    meta, matches = load_public_dataset()
    stake = int(meta.get("default_stake_idr") or 50000)
    min_sample = int(meta.get("min_reliable_sample") or 30)
    vig_pct = float(meta.get("vig_pct") or 6.0)
    cutoff_hr = int(meta.get("cutoff_hour_wib") or 12)
    updated_wib = str(meta.get("updated_at_wib") or "-")

    overall = summarize_segment(matches, default_stake=stake, min_sample=min_sample)
    minor_matches = [m for m in matches if str(m.get("tier", "")).upper() == "MINOR"]
    major_matches = [m for m in matches if str(m.get("tier", "")).upper() == "MAJOR"]
    minor_stats = summarize_segment(minor_matches, default_stake=stake, min_sample=min_sample)
    major_stats = summarize_segment(major_matches, default_stake=stake, min_sample=min_sample)

    st.markdown(
        f"""
        <div class="topbar-shell">
            <div class="eyebrow-tag">60'–66' (0-0) Late-Goal Research • WIB ({cutoff_hr:02d}:00 Cut-Off)</div>
            <h1 class="hero-title">Evaluasi Statistik Gol Babak Akhir Saat Skor 0-0 di Menit 60'–66'</h1>
            <p class="hero-subtitle">
                Portal analitik kuantitatif untuk menelaah peluang terjadinya gol lanjutan (<i>Over 0.5 Goal</i> sisa waktu)
                ketika laga masih imbang 0-0 pada menit 60'–66', dengan akses terbuka untuk kategori <b>MINOR (Free)</b>
                dan akses penuh segmen liga utama pada kategori <b>MAJOR (Berlangganan)</b>.
            </p>
            <div class="meta-strip">
                <span>Pembaruan Data: <b>{updated_wib}</b></span>
                <span>Penyesuaian Margin (Vig): <b>{vig_pct:.1f}%</b></span>
                <span>Ambang Sampel Reliabel: <b>{min_sample} Settled</b></span>
                <span>Acuan Unit: <b>{fmt_idr(stake)}</b></span>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    k1, k2, k3, k4 = st.columns(4)
    sample_tag = "Sampel Reliabel" if overall["sample_reliable"] else f"Low Sample ({overall['settled']}/{min_sample})"
    profit_color = "#34D399" if overall["net_profit"] >= 0 else "#F87171"

    with k1:
        st.markdown(
            f"""
            <div class="kpi-card">
                <div class="kpi-label">Historical Win Rate</div>
                <div class="kpi-val">{overall['win_rate']:.2f}%</div>
                <div class="kpi-sub">Break-Even Ref: {overall['break_even_wr']:.2f}% ({overall['wins']}W–{overall['losses']}L)</div>
            </div>
            """,
            unsafe_allow_html=True,
        )
    with k2:
        st.markdown(
            f"""
            <div class="kpi-card">
                <div class="kpi-label">Net Return & ROI</div>
                <div class="kpi-val" style="color:{profit_color};">{fmt_idr(overall['net_profit'])}</div>
                <div class="kpi-sub">ROI: {overall['roi']:.2f}% • Modal Settled: {fmt_idr(overall['total_stake'])}</div>
            </div>
            """,
            unsafe_allow_html=True,
        )
    with k3:
        st.markdown(
            f"""
            <div class="kpi-card">
                <div class="kpi-label">Settled Sample Size</div>
                <div class="kpi-val">{overall['settled']} Match</div>
                <div class="kpi-sub">Total Tercatat: {overall['total']} • Status: {sample_tag}</div>
            </div>
            """,
            unsafe_allow_html=True,
        )
    with k4:
        st.markdown(
            f"""
            <div class="kpi-card">
                <div class="kpi-label">Max Drawdown</div>
                <div class="kpi-val" style="color:#FBBF24;">{fmt_idr(overall['max_drawdown'])}</div>
                <div class="kpi-sub">Penurunan puncak ke lembah historis</div>
            </div>
            """,
            unsafe_allow_html=True,
        )

    contact_url = _get_contact_handle()

    st.write("")
    t_left, t_right = st.columns(2)
    with t_left:
        st.markdown(
            f"""
            <div class="tier-card">
                <span class="tier-badge-free">MINOR • FREE ACCESS</span>
                <h2 class="tier-title">Akses Terbuka — Kategori MINOR</h2>
                <p class="tier-desc">
                    Etalase data terbuka agar pengunjung dapat memverifikasi ketepatan jam WIB,
                    menit entry (60'–66'), status settlement, dan alur evaluasi secara gratis.
                </p>
                <ul class="tier-list">
                    <li><b>Performa Historis (MINOR):</b> {minor_stats['win_rate']:.2f}% WR ({minor_stats['wins']}W–{minor_stats['losses']}L) • ROI {minor_stats['roi']:.2f}%</li>
                    <li><b>Sampel Settled &amp; Pending:</b> {minor_stats['settled']} settled • {minor_stats['pending']} pending</li>
                    <li><b>Fitur Terbuka:</b> Tabel pertandingan MINOR, waktu WIB, skor entry &amp; akhir, serta filter status</li>
                </ul>
                <a class="tier-cta-btn tier-cta-free" href="#ringkasan-kurva-performa-filter-data">Lihat Data MINOR Gratis ↓</a>
                <div class="tier-subnote">Tanpa pendaftaran atau biaya awal untuk meninjau rekam jejak sistem.</div>
            </div>
            """,
            unsafe_allow_html=True,
        )
    plans_text = _get_major_plans_text()
    payment_text = _get_major_payment_text()

    with t_right:
        st.markdown(
            f"""
            <div class="tier-card-pro">
                <span class="tier-badge-pro">MAJOR • BERLANGGANAN</span>
                <h2 class="tier-title">Akses Anggota — Kategori MAJOR</h2>
                <p class="tier-desc">
                    Fokus pada segmen liga utama dengan ringkasan metrik per kategori,
                    pantauan performa tempo, serta alur aktivasi akses anggota.
                </p>
                <ul class="tier-list">
                    <li><b>Performa Historis (MAJOR):</b> {major_stats['win_rate']:.2f}% WR ({major_stats['wins']}W–{major_stats['losses']}L) • ROI {major_stats['roi']:.2f}%</li>
                    <li><b>Sampel Settled &amp; Pending:</b> {major_stats['settled']} settled • {major_stats['pending']} pending</li>
                    <li><b>Paket Durasi:</b> {plans_text}</li>
                    <li><b>Pembayaran &amp; Konfirmasi:</b> {payment_text}</li>
                </ul>
                <a class="tier-cta-btn tier-cta-pro" href="{contact_url}" target="_blank" rel="noopener noreferrer">Ajukan &amp; Konfirmasi Akses MAJOR →</a>
                <div class="tier-subnote">Evaluasi berbasis data historis &amp; ukuran sampel; bukan jaminan hasil mutlak.</div>
            </div>
            """,
            unsafe_allow_html=True,
        )

    st.write("")
    st.markdown("### Ringkasan Kurva Performa & Filter Data")

    settled_sorted = [m for m in matches if str(m.get("result", "")).upper() in ("WIN", "LOSE")]
    if settled_sorted:
        cum = []
        running = 0
        labels = []
        for idx, m in enumerate(settled_sorted, start=1):
            running += int(m.get("profit_idr") or 0)
            cum.append(running)
            labels.append(f"#{idx} {m.get('home_team', '')} vs {m.get('away_team', '')}")

        fig = go.Figure()
        fig.add_trace(
            go.Scatter(
                x=labels,
                y=cum,
                mode="lines+markers",
                name="Cumulative Net (IDR)",
                line=dict(color="#34D399", width=2.5),
                marker=dict(size=6, color="#34D399"),
            )
        )
        fig.update_layout(
            template="plotly_dark",
            paper_bgcolor="#111827",
            plot_bgcolor="#111827",
            height=290,
            margin=dict(l=16, r=16, t=24, b=16),
            font=dict(family="Inter, sans-serif", color="#CBD5E1", size=12),
            xaxis=dict(showgrid=False, color="#94A3B8"),
            yaxis=dict(gridcolor="rgba(148,163,184,0.12)", color="#94A3B8"),
        )
        st.plotly_chart(fig, use_container_width=True)

    valid_major_code = _get_major_access_code()
    major_unlocked = False

    f1, f2, f3 = st.columns([1.2, 1.2, 1.6])
    with f1:
        tier_choice = st.selectbox("Kategori", ["MINOR (Free)", "MAJOR (Berlangganan)", "Semua"])
    with f2:
        result_choice = st.selectbox("Status Hasil", ["Semua", "WIN", "LOSE", "PENDING", "VOID"])
    with f3:
        search_q = st.text_input("Cari Tim / Liga", placeholder="Ketik nama tim atau liga...").strip().lower()

    if tier_choice in ("MAJOR (Berlangganan)", "Semua"):
        with st.expander("🔐 Akses Member MAJOR (Masukkan Kode Akses)", expanded=(tier_choice == "MAJOR (Berlangganan)")):
            entered_code = st.text_input(
                "Kode Akses Member MAJOR",
                type="password",
                placeholder="Masukkan kode akses dari admin...",
                key="major_code_input",
            ).strip()
            if valid_major_code and entered_code == valid_major_code:
                major_unlocked = True
                st.success("✅ Akses Member MAJOR aktif. Seluruh data liga utama terbuka.")
            elif entered_code:
                st.error("❌ Kode akses tidak valid. Hubungi admin untuk aktivasi langganan MAJOR.")
            else:
                st.info(
                    f"🔒 Detail pertandingan kategori **MAJOR** terkunci untuk publik. "
                    f"Silakan berlangganan dan hubungi admin untuk mendapatkan kode akses: [Hubungi Admin]({contact_url})"
                )

    rows_out: List[Dict[str, Any]] = []
    for m in matches:
        tier_val = str(m.get("tier", "MINOR")).upper()
        if tier_choice.startswith("MINOR") and tier_val != "MINOR":
            continue
        if tier_choice.startswith("MAJOR") and tier_val != "MAJOR":
            continue

        res_val = str(m.get("result", "PENDING")).upper()
        if result_choice != "Semua" and res_val != result_choice:
            continue

        is_locked_major = (tier_val == "MAJOR" and not major_unlocked)

        if search_q:
            if is_locked_major:
                continue
            match_str = f"{m.get('home_team', '')} vs {m.get('away_team', '')} {m.get('league', '')}".lower()
            if search_q not in match_str:
                continue

        rows_out.append(
            {
                "Trading Day": m.get("trading_day", "-"),
                "Jam (WIB)": m.get("entry_time_wib", "-"),
                "Min": f"{m.get('minute_entry', '-')}'",
                "Kategori": tier_val,
                "Match": "🔒 Terkunci (Khusus Member MAJOR)" if is_locked_major else f"{m.get('home_team', '')} vs {m.get('away_team', '')}",
                "Liga": "🔒 MAJOR Tier" if is_locked_major else m.get("league", "-"),
                "Tempo": "-" if is_locked_major else m.get("tempo", "-"),
                "Entry": m.get("score_entry", "0-0"),
                "Final": m.get("final_score", "-"),
                "Status": res_val,
                "Net": fmt_idr(int(m.get("profit_idr") or 0)),
            }
        )

    if rows_out:
        st.dataframe(pd.DataFrame(rows_out), use_container_width=True, hide_index=True)
    else:
        st.info("Tidak ada data pertandingan yang sesuai dengan filter saat ini.")

    st.markdown(
        """
        <div class="disclaimer-box">
            <b>Catatan Metodologi &amp; Risiko:</b> Seluruh data, grafik, dan perhitungan metrik pada situs ini bersifat
            analitik statistik dan riset olahraga. Kinerja masa lalu serta ukuran sampel terbatas tidak menjamin hasil
            di masa depan dan bukan merupakan ajakan taruhan atau nasihat finansial.
        </div>
        """,
        unsafe_allow_html=True,
    )


if __name__ == "__main__":
    main()
