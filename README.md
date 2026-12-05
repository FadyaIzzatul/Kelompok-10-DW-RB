# Capstone Data Wrangling — Kelompok 10 RB (Kasus 10: Indikator SDG Kesetaraan Gender Indonesia)

Repositori proyek akhir mata kuliah **Data Wrangling** (Program Studi Sains Data, Institut Teknologi Sumatera / ITERA) untuk **Kasus 10: Kesetaraan Gender (SDG 5)** menggunakan data multi-sumber yang dapat direproduksi sepenuhnya dari data mentah hingga lapisan analitik dan basis data relasional.

- **Kelas:** Data Wrangling — RB
- **Pembimbing:** Dimas Randa
- **Kasus:** Kasus 10 (Indikator SDG Kesetaraan Gender Indonesia)

## Anggota Tim

| NIM | Nama Lengkap | Peran / Komponen Utama |
| :--- | :--- | :--- |
| `124450051` | Najla Nursyifa | Validasi Otomatis (Silver, Gold, Rekonsiliasi), Kamus Data, & Portofolio |
| `124450062` | Fadya Izzatul 'Aini | Pembersihan Data, Penanganan Anomali/Duplikat, & Pembentukan Panel Gold |
| `124450070` | Fitra Pratama Mega | Ekstraksi Multi-Sumber, Lineage SHA-256, Tabel Nasional Gold, & Dokumentasi |
| `124450082` | Sekar Dini Widya Putri | Koordinasi, penyimpanan SQLite, dan rekonsiliasi nasional |
| `124450130` | Ahmad Zidane Rabbaanee | Normalisasi skema Silver serta transformasi dan panel |

---

## Pertanyaan yang Dijawab

1. Bagaimana menyatukan dan menyeragamkan indikator kesetaraan gender Indonesia dari tiga lembaga berbeda (**BPS**, **ILOSTAT**, dan **World Bank WDI**) ke dalam satu skema tabel Silver yang konsisten secara unit, periode, dan kode wilayah (38 provinsi + nasional `9999`) tanpa kehilangan jejak asal berkas (*provenance*)?
2. Bagaimana menyusun tabel panel siap analisis (**Gold**) untuk tingkat provinsi maupun nasional serta menyimpan hasilnya secara terstruktur ke dalam basis data relasional (**SQLite**) dengan kunci primer yang terdefinisi jelas?
3. Bagaimana perbedaan nilai dan tren antara seri utama (BPS) dan seri pembanding internasional (ILOSTAT & WDI) pada titik-titik tahun yang beririsan di tingkat nasional, serta faktor metodologis apa yang menjelaskan selisih tersebut?

---

## Sumber Data

Seluruh data mentah (lapis **Bronze**) merupakan *snapshot* resmi per 17–20 Oktober 2026 (`15` berkas mentah, `14` tabel sumber, `1.799` baris mentah) yang diverifikasi menggunakan hash SHA-256 pada `data/raw/MANIFEST.csv`:

1. **Badan Pusat Statistik (BPS):** Indikator tingkat provinsi dan nasional (38 provinsi + Indonesia `9999`). Seri `var1360` mengukur perkawinan anak perempuan (SDG 5.3.1) dan `var2003` mengukur proporsi perempuan di posisi manajerial (SDG 5.5.2).
2. **ILOSTAT (International Labour Organization):** Seri pembanding internasional ketenagakerjaan dan posisi manajerial perempuan (`SDG_0552_NOC_RT` dan `SDG_T552_NOC_RT`) lengkap dengan kamus struktur data (*DSD*) untuk validasi `OBS_STATUS`.
3. **World Bank — World Development Indicators (WDI):** Seri pembanding indikator pembangunan dan gender tingkat nasional (`SP.M18.2024.FE.ZS` dan seri terkait).

---

## Alur Pipeline

Seluruh alur dijalankan secara otomatis dalam satu perintah melalui `pipeline.py`:

1. **Bronze (Ekstraksi & Lineage — `src/ekstraksi/`):** Memverifikasi 15 berkas di `data/raw/` dan membaca 14 tabel sumber (CSV, JSON, dan data SDMX dalam CSV beserta metadata JSON). Ekstraksi menggabungkan 1.799 baris dan menyimpan jalur serta SHA-256 sumber.
2. **Silver (Pembersihan & Penyeragaman — `src/silver/`):** Melakukan penyeragaman kode wilayah (38 provinsi + `9999` nasional), standardisasi periode tahunan, pemisahan definisi seri ILOSTAT (`SDG_0552_NOC_RT` vs `SDG_T552_NOC_RT`) tanpa penggabungan paksa, penanganan *missing* dan duplikat, sehingga menghasilkan **`data/silver/silver.parquet`** (`840` baris unik, `11` kolom, `6` seri dari `3` sumber).
3. **Gold (Panel Siap Analisis — `src/gold/`):** Membentuk panel terstruktur tingkat provinsi dan nasional:
   - `data/gold/panel_gold.parquet` (`840` baris)
   - `data/gold/panel_provinsi.parquet` (`762` baris)
   - `data/gold/panel_nasional.parquet` (`78` baris) & `data/gold/tabel_nasional_gold.csv`
4. **Penyimpanan SQL (SQLite — `src/silver/` & `src/gold/`):** Memuat tabel Silver dan Gold ke basis data relasional SQLite dengan DDL berkunci primer (`PRIMARY KEY`) untuk kebutuhan kueri analitik terstruktur.
5. **Integrasi & Rekonsiliasi Nasional (`src/gold/rekonsiliasi.py`):** Membandingkan tiga pasangan indikator pada 8 tahun irisan unik. `data/gold/rekonsiliasi_berpasangan.csv` memuat 10 baris berpasangan dengan kategori selisih dan 41 baris dengan satu nilai.
6. **Validasi Otomatis (`src/validasi/`):** Menjalankan **10 aturan validasi** (5 aturan lapisan Silver + 5 aturan lapisan Gold & rekonsiliasi) yang seluruhnya berstatus **LOLOS (`10/10`)** dan dicatat ke `reports/validasi.md`.

---

## Temuan Utama

- **Integritas & Konsistensi Data:** Dari `1.799` baris mentah lintas 3 sumber, proses pembersihan dan deduplikasi menghasilkan tepat **`840` observasi unik** pada `6` seri bersatuan tunggal (`Persen`) tanpa pelanggaran rentang nilai `[0, 100]` maupun sel yatim antara Gold dan Silver (`10/10` aturan validasi lolos).
- **Pemisahan Definisi Indikator:** Pada data ILOSTAT, kode seri `SDG_0552_NOC_RT` (proporsi perempuan di posisi manajerial senior dan menengah) dan `SDG_T552_NOC_RT` (proporsi perempuan di total posisi manajerial) memiliki cakupan populasi yang berbeda sehingga wajib dipertahankan sebagai dua seri terpisah.
- **Hasil Rekonsiliasi Nasional:** Ditemukan **3 pasangan indikator** yang beririsan pada **8 tahun berbeda (10 titik perbandingan)** di tingkat nasional; selisih nilai antara catatan nasional BPS dan estimasi pembanding internasional (ILOSTAT/WDI) terdokumentasi dan dijelaskan berdasarkan perbedaan metodologi survei serta cakupan definisi, bukan dihapus.

---

## Reproduksi

Gunakan Python dengan SQLite 3.37 atau lebih baru. Di PowerShell, buat lingkungan dengan `python -m venv .venv`, lalu aktifkan dengan `.\.venv\Scripts\Activate.ps1`.

```bash
git clone https://github.com/FadyaIzzatul/Kelompok-10-DW-RB.git && cd Kelompok-10-DW-RB
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
python unduh_data.py --kasus 10
python pipeline.py
python -m src.common.skema data/silver/silver.parquet
```

## Struktur Folder

```text
Kelompok-10-DW-RB/
├── unduh_data.py                  # Skrip pengunduh data mentah Kasus 10 & verifikasi SHA-256
├── pipeline.py                    # Ekstraksi, Silver, Gold, validasi, dan SQLite
├── requirements.txt               # Daftar versi minimum dependensi Python
├── log-keputusan.csv              # Log seluruh keputusan data wrangling dan dampak baris
├── AI_LOG.md                      # Catatan penggunaan AI seluruh anggota kelompok
├── README.md                      # Dokumentasi utama proyek & panduan reproduksi
├── data/
│   ├── silver/                    # Keluaran lapisan Silver (silver.parquet)
│   └── gold/                      # Keluaran panel Gold & tabel rekonsiliasi nasional
├── docs/
│   └── data-dictionary.md         # Kamus data lengkap 11 kolom Silver & spesifikasi Gold
├── reports/
│   ├── tim.md                     # Laporan akhir terintegrasi Kelompok 10 RB
│   ├── validasi.md                # Laporan otomatis hasil 10 aturan validasi
│   └── individu/                  # Laporan individu masing-masing anggota (<nim>.md)
├── results/
│   └── <nim>/metrics.json         # Bukti metrik terukur setiap anggota
└── src/
    ├── common/                    # Utilitas starter (manifest, pemeriksa skema, pencatat metrik)
    ├── ekstraksi/                 # Pembaca format mentah & pencatatan lineage
    ├── silver/                    # Profil data, pembersihan, penyeragaman skema, & SQL Silver
    ├── gold/                      # Pembentukan panel Gold, penyimpanan SQL, & rekonsiliasi
    └── validasi/                  # 10 aturan validasi otomatis Silver, Gold, & rekonsiliasi
