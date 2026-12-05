
# Laporan Tim 10 — Kasus 10: Kesetaraan Gender (SDG 5)

## Ringkasan

Tim 10 mengolah data indikator kesetaraan gender (SDG 5) dari tiga sumber, yaitu Badan Pusat Statistik (BPS), World Development Indicators (WDI), dan ILOSTAT. Kasus ini mencakup dua indikator utama, yaitu perkawinan anak perempuan (SDG 5.3.1) dan proporsi perempuan pada posisi manajerial (SDG 5.5.2).

Seri utama tingkat provinsi terdiri atas `var1360` dari BPS untuk indikator perkawinan anak perempuan dan `var2003` dari BPS untuk indikator perempuan pada posisi manajerial. Data pembanding nasional berasal dari WDI dan ILOSTAT. Hasil pengolahan menghasilkan **840 baris data Silver, 6 seri, dan 39 wilayah**. Temuan utama menunjukkan bahwa perbedaan definisi indikator, cakupan wilayah, format, dan status pengamatan perlu diperhatikan agar integrasi data tidak menghasilkan interpretasi yang keliru.

## Data dan lineage

Data mentah berasal dari tiga sumber dengan rincian berikut.

| Sumber | Berkas yang dibaca | Format |
|---|---:|---|
| BPS | 4 | CSV dan JSON |
| WDI | 5 | JSON |
| ILOSTAT | 5 | CSV dan JSON |
| **Total** | **14** | **CSV dan JSON** |

Berdasarkan `data/raw/MANIFEST.csv`, terdapat 15 berkas dalam manifest. Satu berkas tambahan berupa `manifest_asal.json` merupakan catatan asal unduhan, bukan tabel sumber yang dibaca oleh komponen ekstraksi. Dengan demikian, terdapat 14 berkas sumber yang diproses.

Setiap pembaca menambahkan `_berkas_raw` sebagai jalur relatif terhadap `data/raw/` dan `_sha256_raw` dari `sha256_raw()` pada manifest. Di awal pipeline, `periksa()` menghitung kembali SHA-256 setiap berkas dan mencocokkannya dengan manifest. Silver dan Gold membawa kedua kolom hingga ke tabel nasional, sehingga setiap angka dapat ditelusuri ke berkas asal. [Pembaca data](../src/ekstraksi/) · [Utilitas manifest](../src/common/manifest.py)

Ekstraksi membaca **1.799 baris** dari 14 tabel sumber, termasuk metadata. Silver memuat **840 observasi**, terdiri dari 784 observasi BPS, 20 ILOSTAT, dan 36 WDI. [Parquet Silver](../data/silver/silver.parquet)

Snapshot data mentah yang digunakan bertanggal 20 Oktober 2026. Setiap perubahan hasil tarik ulang API perlu dibandingkan dengan snapshot tersebut berdasarkan isi data dan hash berkas, bukan hanya berdasarkan waktu pengunduhan.

### Penyimpanan Bronze, Silver, dan Gold

Respons JSON mentah disimpan sebagai dokumen di Bronze untuk mempertahankan struktur bersarang, metadata, dan bentuk respons sumber. Keutuhan setiap berkas diperiksa terhadap `MANIFEST.csv`, sehingga snapshot bisa dipakai untuk audit dan ekstraksi ulang. Silver dan Gold memakai SQLite `STRICT` (versi 3.37 atau lebih baru) karena observasinya sudah berbentuk baris dengan tipe dan kunci yang konsisten. SQLite menyediakan satu berkas lokal tanpa server, transaksi untuk mengganti satu snapshot, serta kueri SQL untuk agregasi, pemeriksaan duplikat, dan penggabungan seri. Kolom `_berkas_raw` dan `_sha256_raw` menghubungkan observasi SQL dengan berkas Bronze.

`python pipeline.py` membentuk `data/capstone.sqlite3` dari keluaran Silver dan Gold yang sama dengan Parquet. Berkas SQLite dibuat ulang secara lokal dan dikecualikan dari Git. DDL ada di [skema Silver](../src/silver/silver.sql) dan [skema Gold](../src/gold/gold.sql).

| Tabel atau view SQLite | Butir identifikasi baris | Hasil SQLite | Pembanding |
| --- | --- | ---: | --- |
| `silver` | Sumber, seri, wilayah, periode, rincian, dan berkas asal | 840 | `silver.parquet` (840) |
| `panel_gold` | Wilayah, periode, dan seri | 840 | `panel_gold.parquet` (840) |
| `panel_provinsi` | Wilayah, periode, dan seri dari panel Gold | 762 | `panel_provinsi.parquet` (762) |
| `tabel_nasional` | Periode dan seri | 78 | `panel_nasional.parquet` (78) |
| `rekonsiliasi` | Periode, seri BPS, dan seri pembanding | 10 | Tiga pasangan seri pada delapan tahun unik yang beririsan |

SQLite memuat baris rekonsiliasi dengan dua nilai dan menyimpan kunci asing ke kedua observasi nasional. CSV rekonsiliasi juga mempertahankan baris dengan satu nilai.

## Masalah data dan penanganannya

Pemeriksaan kualitas data dilakukan melalui profiling seri utama dan pembanding, pemeriksaan anomali, serta pencatatan keputusan pembersihan. Beberapa aspek yang diperhatikan meliputi:

| Masalah | Baris atau sel terdampak | Keputusan | Alternatif yang ditolak | ID log |
|---|---:|---|---|---|
| Missing | 10 sel BPS (4 `var1360`, 6 `var2003`) | Pertahankan kekosongan publikasi pada panel audit. Silver hanya menyimpan observasi yang tersedia. | Imputasi dengan rerata regional, nilai provinsi induk, atau periode terdekat. | K-009, K-010 |
| Outlier | 5 observasi `var2003` | Pertahankan nilai dalam rentang sah dan catat hasil penandaan pada audit anomali. Parquet Gold saat ini memuat penanda patahan ILO, sedangkan lima outlier BPS dilacak lewat audit dan log. | Hapus observasi, winsorisasi, atau ganti nilainya. | K-012, K-014 |
| Patahan seri | 4 observasi ILOSTAT | Pertahankan `OBS_STATUS=B` dan tandai `patahan_seri` di Gold. | Buang observasi atau sambung tren lintas patahan tanpa penanda. | K-013, K-015 |
| Duplikat | 784 salinan JSON BPS yang identik dengan observasi CSV. Seleksi Gold menyisihkan 0 baris Silver. | Gunakan CSV BPS kanonik. Untuk sel Gold lintas snapshot, prioritaskan tanggal terbaru dan CSV pada tanggal yang sama. | Gandakan observasi atau rata-ratakan nilai antar-snapshot. | K-011, K-015 |
| Format dan satuan | 840 observasi tahunan dipertahankan di Gold. Koreksi unit mencakup 391 baris `var2003`. | Seragamkan kode, satuan persen, dan periode tahunan `YYYY`. Gunakan rincian agregat yang sesuai. | Biarkan unit kosong, gabung kategori rincian, atau rata-ratakan bulan dan semester. | K-002–K-007, K-016, K-017 |
| Wilayah | 64 sel struktural pada empat daerah otonom baru Papua dalam dua seri × delapan tahun. Sebanyak 0 baris historis dipindahkan. | Gunakan kode 38 provinsi dan pertahankan riwayat wilayah sesuai publikasi. Tandai kekosongan historis sebagai struktural. | Bagi nilai provinsi induk menurut estimasi bobot populasi atau isi mundur. | K-001, K-008 |

Terdapat **18 keputusan**, K-001 sampai K-018. Angka sel missing dan struktural dihitung terhadap kisi wilayah × periode × seri, sedangkan dampak keputusan dapat dibaca pada `dampak_baris`. [Log keputusan](../log-keputusan.csv) · [Audit kelengkapan](kelengkapan_panel_tugas7.md) · [Audit anomali dan deduplikasi](anomali_deduplikasi_tugas8.md)

Artefak pendukung pemeriksaan meliputi:

- `reports/profil_seri_utama.md`
- `reports/profil_seri_pembanding.md`
- `reports/anomali_deduplikasi_tugas8.md`
- `log-keputusan.csv`

Dengan pencatatan tersebut, proses penanganan masalah data dapat ditelusuri kembali berdasarkan keputusan yang telah dibuat.

## Integrasi dan rekonsiliasi

Integrasi dilakukan dengan membedakan seri utama tingkat provinsi dan seri pembanding nasional. Seri utama berasal dari BPS, yaitu `var1360` untuk SDG 5.3.1 dan `var2003` untuk SDG 5.5.2.

Seri pembanding nasional yang digunakan meliputi:

| Sumber | Kode seri | Keterangan |
|---|---|---|
| WDI | `SP.M18.2024.FE.ZS` | Pembanding indikator perkawinan anak perempuan |
| WDI | `SG.GEN.PARL.ZS` | Konteks proporsi perempuan di parlemen |
| ILOSTAT | `SDG_0552_NOC_RT` | Pembanding indikator SDG 5.5.2 |
| ILOSTAT | `SDG_T552_NOC_RT` | Definisi pembanding ILO lainnya untuk SDG 5.5.2 |

Kedua seri ILOSTAT tidak langsung digabungkan karena memiliki definisi yang perlu diperiksa melalui metadata dan Data Structure Definition (DSD). Pemilihan seri pembanding harus mempertimbangkan kesesuaian definisinya dengan data BPS.

Pipeline membentuk [CSV rekonsiliasi](../data/gold/rekonsiliasi_berpasangan.csv) dari Gold nasional. Tabel berisi 10 baris berpasangan dan 41 baris dengan satu nilai. Selisih dan kategori kosong pada baris dengan satu nilai. [Audit keterbandingan](task28_integrasi_rekonsiliasi.md)

Perbedaan nilai antarseri perlu dianalisis berdasarkan definisi indikator, metode pengukuran, periode pembaruan atau vintage, serta cakupan dan granularitas data. Oleh karena itu, selisih antarseri tidak langsung dianggap sebagai kesalahan data. Khusus indikator perkawinan anak, batas umur yang digunakan pada seri BPS dan WDI perlu diperhatikan sebelum dilakukan perbandingan.

### Hasil Rekonsiliasi dan Analisis Selisih

Rekonsiliasi dilakukan dengan membandingkan nilai nasional BPS dengan seri pembanding ILOSTAT dan WDI pada periode yang memiliki data di kedua sumber. Selisih dihitung menggunakan rumus nilai BPS dikurangi nilai pembanding dalam poin persentase (pp).

| Pasangan seri | Periode | Nilai BPS (%) | Nilai pembanding (%) | Selisih (pp) | Kategori | Kunci data Gold |
|---|---:|---:|---:|---:|---|---|
| `var2003` – `SDG_T552_NOC_RT` | 2015 | 22,320 | 22,379 | -0,059 | Definisi | `var2003/2015` dan `SDG_T552_NOC_RT/2015` |
| `var2003` – `SDG_T552_NOC_RT` | 2016 | 23,600 | 44,780 | -21,180 | Tidak terjelaskan | `var2003/2016` dan `SDG_T552_NOC_RT/2016` |
| `var2003` – `SDG_T552_NOC_RT` | 2017 | 26,560 | 27,459 | -0,899 | Definisi | `var2003/2017` dan `SDG_T552_NOC_RT/2017` |
| `var2003` – `SDG_T552_NOC_RT` | 2019 | 30,370 | 29,567 | +0,803 | Definisi | `var2003/2019` dan `SDG_T552_NOC_RT/2019` |
| `var2003` – `SDG_T552_NOC_RT` | 2020 | 33,080 | 32,614 | +0,466 | Definisi | `var2003/2020` dan `SDG_T552_NOC_RT/2020` |
| `var2003` – `SDG_T552_NOC_RT` | 2021 | 32,500 | 32,438 | +0,062 | Metode | `var2003/2021` dan `SDG_T552_NOC_RT/2021` |
| `var2003` – `SDG_T552_NOC_RT` | 2022 | 32,260 | 31,665 | +0,595 | Definisi | `var2003/2022` dan `SDG_T552_NOC_RT/2022` |
| `var2003` – `SDG_T552_NOC_RT` | 2023 | 35,020 | 33,133 | +1,887 | Definisi | `var2003/2023` dan `SDG_T552_NOC_RT/2023` |
| `var2003` – `SDG_0552_NOC_RT` | 2023 | 35,020 | 24,895 | +10,125 | Cakupan | `var2003/2023` dan `SDG_0552_NOC_RT/2023` |
| `var1360` – `SP.M18.2024.FE.ZS` | 2017 | 11,540 | 16,300 | -4,760 | Metode | `var1360/2017` dan `SP.M18.2024.FE.ZS/2017` |

#### Penjelasan Kategori Perbedaan

**1. Definisi**

DSD ILO menunjukkan bahwa `SDG_T552_NOC_RT` mencakup seluruh manajemen dalam golongan utama ISCO 1. Ini pembanding terdekat untuk `var2003`, yang mencakup jabatan manajerial lintas lapangan usaha. Metadata BPS belum merinci padanan jabatan secara langsung. Lihat K-003 dan K-005.

**2. Cakupan**

Perbandingan `var2003` dengan `SDG_0552_NOC_RT` memiliki perbedaan cakupan. Seri ILOSTAT ini mencakup senior dan middle management, sedangkan `SDG_T552_NOC_RT` mencakup total management. Oleh karena itu, kedua seri dipertahankan secara terpisah sesuai keputusan K-004 dan K-018.

**3. Tidak Terjelaskan**

Pada 2016, selisih `var2003` dengan `SDG_T552_NOC_RT` mencapai −21,180 pp. CSV mentah menunjukkan 23,60% di BPS dan 44,780% di ILO. Catatan ILO menyebut pengolahan mikrodata LFS, dengan status dan catatan indikator kosong untuk 2016. Gelombang survei, pemetaan jabatan, dan bobot merupakan dugaan yang belum terkonfirmasi. [Rincian penelusuran](task28_integrasi_rekonsiliasi.md)

**4. Metode**

Pada 2017, `var1360` dan `SP.M18.2024.FE.ZS` berselisih −4,760 pp. Metadata kedua sumber menetapkan perempuan umur 20–24 tahun yang pertama menikah atau hidup bersama sebelum usia 18. Susenas BPS dan kompilasi UNICEF/DHS pada WDI menggunakan proses survei dan kompilasi berbeda. Pada 2021, ILO menandai revisi metodologi dengan `OBS_STATUS=B`. Lihat K-002, K-007, dan K-013.

#### Sumber dan Penelusuran Setiap Angka

Nilai pada tabel dapat diperiksa melalui `data/gold/tabel_nasional_gold.csv` dengan mencocokkan kolom `seri_kode` dan `periode` sesuai kunci data Gold pada tabel rekonsiliasi.

| Seri | Berkas sumber (`_berkas_raw`) | Keputusan terkait |
|---|---|---|
| `var2003` | `bps/2026-10-20/sdg5_5_5_2_v2003.csv` | K-003 |
| `var1360` | `bps/2026-10-20/sdg5_5_3_1_v1360.csv` | K-002 |
| `SDG_T552_NOC_RT` | `ilostat/2026-10-20/data/DF_SDG_T552_NOC_RT.csv` | K-005, K-018 |
| `SDG_0552_NOC_RT` | `ilostat/2026-10-20/data/DF_SDG_0552_NOC_RT.csv` | K-004, K-018 |
| `SP.M18.2024.FE.ZS` | `wdi/2026-10-20/data/kelompok-07-hal-01.json` | K-007 |

Setiap baris tabel detail juga memiliki kolom `_sha256_raw` sebagai identitas hash berkas sumber. Sementara itu, `log-keputusan.csv` digunakan untuk memeriksa alasan penetapan kode, satuan, dan pemisahan seri.

Sepuluh perbandingan mencakup tiga pasangan seri pada delapan tahun unik. Median selisih bertanda adalah **+0,264 pp**. Seri `SG.GEN.PARL.ZS` tersedia di Gold nasional sebagai konteks keterwakilan perempuan di parlemen.

## Validasi dan reproduksibilitas

**10 dari 10 aturan lulus** pada [laporan validasi](validasi.md). Silver lulus pemeriksaan rentang persen, keunikan kunci, konsistensi satuan, pemisahan dua definisi ILO, dan kesesuaian status observasi dengan DSD. Gold lulus keunikan kunci panel, konsistensi satuan, kecocokan sel Gold dengan Silver, integritas periode nasional, dan pemeriksaan selisih, kategori, serta catatan rekonsiliasi. Skema minimal juga lulus untuk 840 baris, enam seri, 39 wilayah, dan enam berkas sumber observasi.

Pada klon uji dari commit `e841e11`, paket Kasus 10 diunduh dan 15 berkas lolos verifikasi manifest. Keluaran yang akan dibuat ulang dipindahkan dari jalurnya sebelum pengukuran. Satu kali eksekusi `python pipeline.py` memerlukan **3,86 detik** waktu dinding pada Windows, Python 3.13.7, dan SQLite 3.50.4, dengan dependensi sudah terpasang. Waktu mencakup mulai proses Python sampai SQLite selesai. Klon, unduhan, dan instalasi paket berada di luar pengukuran.

Perintah ini juga tercantum di [README](../README.md#reproduksi). Di PowerShell, buat lingkungan dengan `python -m venv .venv`, lalu aktifkan dengan `.\.venv\Scripts\Activate.ps1`.

```bash
git clone https://github.com/FadyaIzzatul/Kelompok-10-DW-RB.git && cd Kelompok-10-DW-RB
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
python unduh_data.py --kasus 10
python pipeline.py
python -m src.common.skema data/silver/silver.parquet
```

Angka laporan dapat diperiksa ulang langsung dari artefak yang di-commit:

```python
import pandas as pd

silver = pd.read_parquet("data/silver/silver.parquet")
print(silver.shape, silver["wilayah_kode"].nunique(), silver.groupby(["sumber", "seri_kode"]).size())
for nama in ("panel_gold", "panel_provinsi", "panel_nasional"):
    print(nama, len(pd.read_parquet(f"data/gold/{nama}.parquet")))
rek = pd.read_csv("data/gold/rekonsiliasi_berpasangan.csv")
dua_nilai = rek.dropna(subset=["selisih_pp"])
print(len(rek), len(dua_nilai), dua_nilai["periode"].nunique(), dua_nilai["selisih_pp"].median())
log = pd.read_csv("log-keputusan.csv")
print(len(log), log[["id", "dampak_baris"]].to_string(index=False))
```

Analisis revisi antar-rilis arsip WDI dan perbandingan waktu maupun memori antara pandas dan DuckDB belum dikerjakan. Pengukuran di atas berlaku untuk satu eksekusi lokal. Cakupan dan metode setiap sumber membatasi interpretasi selisih, terutama pada 2016 yang penyebabnya belum terkonfirmasi.

## Pembagian kerja

| Anggota | NIM | Komponen | Tugas sampingan | Bagian laporan yang ditulis atau didukung oleh bukti anggota |
|---|---|---|---|---|
| Fitra Pratama Mega | 124450070 | Ekstraksi dan lineage | Analis utama | Ringkasan, Data dan lineage, serta dasar Integrasi dan rekonsiliasi |
| Fadya Izzatul 'Aini | 124450062 | Profil dan pembersihan | Penjaga data dan evaluasi | Masalah data dan penanganannya melalui audit missing, anomali, serta keputusan Gold |
| Ahmad Zidane Rabbaanee | 124450130 | Transformasi dan panel | Integrator | Penyeragaman pada Masalah data dan penanganannya serta bukti pembentukan panel |
| Sekar Dini Widya Putri | 124450082 | Integrasi, penyimpanan, dan skala | Koordinator | Penyimpanan SQLite, Integrasi dan rekonsiliasi, dan penyuntingan laporan akhir |
| Najla Nursyifa | 124450051 | Validasi dan dokumentasi | Reproduksi dan demo | Validasi dan reproduksibilitas melalui pemeriksaan otomatis serta dokumentasi skema |
