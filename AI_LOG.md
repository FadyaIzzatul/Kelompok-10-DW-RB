# AI_LOG — <Nama tim>

Satu baris per pemakaian AI yang bermakna (ChatGPT, Claude, Copilot, Bravais, dan sejenisnya).
Ringkas dan jujur; transkrip penuh tidak diminta. Yang dinilai bukan "pakai AI atau tidak",
melainkan "mengerti atau tidak" — isi kolom terakhir dengan apa yang Anda ubah dari keluarannya.

| Tanggal | Siapa (NIM) | Alat | Untuk apa | Apa yang diubah dari keluarannya |
|---|---|---|---|---|
| 2026-11-18 | 124450051 | Gemini | T-13: menyusun 5 aturan validasi awal Silver di `src/validasi/__init__.py` | Menyesuaikan pembacaan `OBS_STATUS` agar menelusuri kolom JSON `rincian` dan berkas DSD lokal `data/raw/ilostat/2026-10-20/dsd/` karena skema 11 kolom Silver tidak menyimpan kolom `obs_status` terpisah, serta memverifikasi 840 baris data riil |
| 2026-11-20 | 124450051 | Gemini | T-14 & T-19: dokumentasi kamus data 11 kolom Silver dan lineage di `docs/data-dictionary.md` | Mencocokkan tipe data, contoh nilai aktual, dan hash SHA-256 setiap berkas mentah terhadap `data/silver/silver.parquet` dan `MANIFEST.csv` kelompok |
| 2026-11-29 | 124450051 | Gemini | T-25: memperluas validasi menjadi 10 aturan untuk lapisan Gold dan rekonsiliasi | Menyesuaikan kunci dictionary `gold.jalankan()` (`kandidat_gold`, `gold_provinsi`, `gold_nasional`) dan berkas `rekonsiliasi_nasional_kasus10.csv` sesuai kode `src/gold/` tim, menambah toleransi numerik `1e-6`, serta menguji `python pipeline.py` (10/10 LOLOS) |
