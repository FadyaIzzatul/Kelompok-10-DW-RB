# Bukti Pembentukan Tabel Nasional Gold — Task #22

## 1. Tujuan

Tabel nasional Gold disusun untuk menampilkan enam seri indikator nasional BPS, ILOSTAT, dan World Development Indicators (WDI) berdasarkan periode. Tabel disediakan dalam dua bentuk, yaitu tabel detail dan tabel berdampingan.

## 2. Alur Pembentukan

Pembentukan tabel dilakukan melalui pipeline utama dengan menjalankan:

    python pipeline.py

Urutan proses pembentukan tabel adalah:

1. `pipeline.py` menjalankan tahapan ekstraksi, Silver, Gold, dan validasi.
2. Tahap Gold dijalankan melalui `gold.jalankan()` pada `src/gold/__init__.py`.
3. Fungsi `pilih_satu_nilai_gold()` pada `src/gold/seleksi_gold.py` menyeleksi data nasional.
4. Hasil seleksi diteruskan ke `buat_tabel_nasional_gold()` pada `src/gold/rekonsiliasi_nasional.py`.
5. Fungsi tersebut membentuk tabel detail dan tabel berdampingan, kemudian menyimpannya di `data/gold/`.

## 3. Hasil Tabel

Terdapat dua keluaran:

- `data/gold/tabel_nasional_gold.csv`: tabel detail, satu baris untuk setiap observasi.
- `data/gold/tabel_nasional_gold_berdampingan.csv`: tabel berdampingan, satu baris untuk setiap periode dan kolom terpisah untuk setiap seri.

Tabel berdampingan memuat nilai, sumber, keterangan asal nasional, nama berkas mentah, dan SHA-256 untuk masing-masing seri.

## 4. Keterlacakan Asal Data

Setiap angka dapat ditelusuri melalui kombinasi periode dan kode seri pada tabel detail.

Informasi keterlacakan terdiri dari:

- `sumber`: menunjukkan sumber data, yaitu BPS, ILOSTAT, atau WDI.
- `asal_nasional`: menjelaskan identifikasi baris nasional Indonesia.
- `_berkas_raw`: menunjukkan lokasi relatif berkas sumber di dalam data mentah.
- `_sha256_raw`: menunjukkan hash SHA-256 berkas sumber yang berasal dari MANIFEST.csv.

Hash SHA-256 ditempelkan pada tahap ekstraksi melalui fungsi `sha256_raw()` di `src/common/manifest.py`, bukan ditulis secara manual.

## 5. Pemeriksaan Hasil

Hasil tabel detail dan tabel berdampingan diperiksa dengan mencocokkan setiap nilai berdasarkan periode dan kode seri.

Pemeriksaan menunjukkan:
- 78 observasi pada tabel detail.
- 6 seri nasional.
- 31 periode pada tabel berdampingan.
- Tidak ditemukan duplikasi kombinasi periode dan seri.
- Nilai serta informasi keterlacakan pada kedua tabel sesuai.

Sel kosong pada tabel berdampingan menunjukkan bahwa seri tersebut tidak memiliki observasi pada periode terkait, bukan nilai nol.

## 6. Berkas Kode dan Hasil

- `pipeline.py`
- `src/gold/__init__.py`
- `src/gold/seleksi_gold.py`
- `src/gold/rekonsiliasi_nasional.py`
- `src/common/manifest.py`
- `data/gold/tabel_nasional_gold.csv`
- `data/gold/tabel_nasional_gold_berdampingan.csv`