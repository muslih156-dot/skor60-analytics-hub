# Late-Goal & 60'-66' (0-0) Football Analytics Hub

Repositori publik untuk menampilkan analisis statistik pertandingan sepak bola yang masih imbang **0-0 pada rentang menit 60'–66'** (evaluasi *Over 0.5 Goal* sisa waktu), dengan pemisahan akses **MINOR (Free)** dan **MAJOR (Berlangganan)** serta fokus pada transparansi metrik statistik.

## Prinsip Utama
* **Fokus Data & Probabilitas:** Menyajikan *Win Rate*, *Break-Even Win Rate*, *Net Profit / ROI*, *Maximum Drawdown*, dan ukuran sampel (*settled sample size*) secara terbuka.
* **Kejujuran Ukuran Sampel:** Segmen dengan jumlah pertandingan *settled* yang masih kecil ditandai sebagai *Low Sample Size* agar pembaca menilai reliabilitas data secara objektif.
* **Standar Waktu:** Seluruh waktu pencatatan dan *trading day* menggunakan zona waktu **WIB (`Asia/Jakarta`, UTC+7)** dengan *cut-off* harian pukul **12:00 WIB**.

## Struktur Repositori
* `app.py` — Aplikasi web analitik publik berbasis Streamlit dengan tema *dark slate* dan tipografi angka presisi.
* `metrics.py` — Modul perhitungan metrik statistik, *break-even*, *drawdown*, dan pemisahan segmen `MINOR` vs `MAJOR`.
* `data_public.py` — Modul pembacaan data publik dengan *caching* serta pemisahan status akses `MINOR` (Free) dan `MAJOR` (Berlangganan).
* `data/public_matches.sample.json` — Contoh struktur data publik untuk pengujian tampilan awal.
* `requirements.txt` — Dependensi minimal aplikasi Streamlit.
* `.gitignore` — Aturan pengecualian file lokal, kredensial, dan berkas internal.

## Disclaimer
Seluruh data, grafik, probabilitas, dan simulasi pada repositori dan situs ini disusun untuk keperluan riset statistik dan analitik olahraga. Performa historis maupun estimasi tidak menjamin hasil di masa depan dan bukan merupakan ajakan taruhan atau nasihat finansial.
