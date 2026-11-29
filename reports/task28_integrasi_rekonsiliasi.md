# Task 28 – Integrasi dan Rekonsiliasi Data

## 1. Tujuan Rekonsiliasi

Rekonsiliasi dilakukan dengan membandingkan indikator utama dari BPS dengan indikator pembanding dari ILOSTAT dan World Development Indicators (WDI). Perbandingan hanya dilakukan pada periode yang memiliki data dari kedua sumber.

Selisih dihitung menggunakan rumus:

**Selisih = Nilai BPS − Nilai Pembanding**

Seluruh nilai dinyatakan dalam persen (%), sedangkan selisih dinyatakan dalam poin persentase (pp).

`python pipeline.py` membentuk [CSV rekonsiliasi](../data/gold/rekonsiliasi_berpasangan.csv) langsung dari tabel nasional Gold. Untuk tiap pasangan, CSV mencakup gabungan tahun observasi kedua seri. Dari 51 baris, 10 memiliki dua nilai dan 41 hanya memiliki satu nilai. Pada 41 baris itu, selisih dan kategori kosong. SQLite memuat 10 baris yang memiliki dua nilai, sesuai skema penyimpanan Tahap 5.

## 2. Hasil Perbandingan Data

| No. | Pasangan Seri | Periode | Nilai BPS (%) | Nilai Pembanding (%) | Selisih (pp) | Kategori |
|---|---|---:|---:|---:|---:|---|
| 1 | `var2003` – `SDG_T552_NOC_RT` | 2015 | 22,320 | 22,379 | -0,059 | Definisi |
| 2 | `var2003` – `SDG_T552_NOC_RT` | 2016 | 23,600 | 44,780 | -21,180 | Tidak terjelaskan |
| 3 | `var2003` – `SDG_T552_NOC_RT` | 2017 | 26,560 | 27,459 | -0,899 | Definisi |
| 4 | `var2003` – `SDG_T552_NOC_RT` | 2019 | 30,370 | 29,567 | +0,803 | Definisi |
| 5 | `var2003` – `SDG_T552_NOC_RT` | 2020 | 33,080 | 32,614 | +0,466 | Definisi |
| 6 | `var2003` – `SDG_T552_NOC_RT` | 2021 | 32,500 | 32,438 | +0,062 | Metode |
| 7 | `var2003` – `SDG_T552_NOC_RT` | 2022 | 32,260 | 31,665 | +0,595 | Definisi |
| 8 | `var2003` – `SDG_T552_NOC_RT` | 2023 | 35,020 | 33,133 | +1,887 | Definisi |
| 9 | `var2003` – `SDG_0552_NOC_RT` | 2023 | 35,020 | 24,895 | +10,125 | Cakupan |
| 10 | `var1360` – `SP.M18.2024.FE.ZS` | 2017 | 11,540 | 16,300 | -4,760 | Metode |

## 3. Penjelasan Kategori Selisih

**Definisi**

Perbedaan nilai dapat berkaitan dengan definisi indikator yang digunakan oleh masing-masing sumber. Seri `var2003` dari BPS dibandingkan dengan `SDG_T552_NOC_RT` dari ILOSTAT. Walaupun keduanya berkaitan dengan keterwakilan perempuan dalam posisi manajerial, definisi operasional dan pengukurannya perlu diperhatikan.

**Cakupan**

Perbandingan `var2003` dengan `SDG_0552_NOC_RT` memiliki perbedaan cakupan. Seri `SDG_0552_NOC_RT` mengukur senior and middle management, sedangkan `SDG_T552_NOC_RT` mengukur total management. Karena cakupannya berbeda, kedua seri ILOSTAT tidak digabungkan menjadi satu seri.

**Metode**

Perbandingan `var1360` dengan `SP.M18.2024.FE.ZS` pada 2017 menunjukkan selisih −4,760 poin persentase. Catatan JSON BPS menyatakan bahwa Susenas mengukur perempuan umur 20–24 tahun yang pertama kali menikah atau hidup bersama sebelum usia 18. Metadata WDI mengonfirmasi populasi dan ambang sebelum ulang tahun ke-18 yang sama, termasuk hidup bersama. Perbedaan metode survei dan kompilasi estimasi perlu diperhatikan saat membaca selisih. Untuk ILO pada 2021, `OBS_STATUS=B` dan `NOTE_INDICATOR` menandai revisi metodologi. [Metadata WDI](https://databank.worldbank.org/metadataglossary/health-nutrition-and-population-statistics/series/SP.M18.2024.FE.ZS)

**Tidak terjelaskan**

Selisih terbesar pada perbandingan `var2003` dan `SDG_T552_NOC_RT` terjadi pada 2016, yaitu −21,180 poin persentase. Penelusuran CSV mentah menemukan 23,60 di BPS dan 44,780 di ILO. CSV ILO menyebut pengolahan mikrodata LFS pada `NOTE_SOURCE`, dengan `OBS_STATUS` dan `NOTE_INDICATOR` kosong untuk 2016. Seri ILO mencatat 22,379 pada 2015 dan 27,459 pada 2017. DSD dan catatan BPS tidak merinci gelombang survei, pemetaan jabatan, atau bobot mikrodata pada observasi 2016. Ketiganya merupakan dugaan yang belum terkonfirmasi. Nilai sumber dipertahankan.

### Pembanding ILO yang paling sebanding

DSD `SDG_T552_NOC_RT` mencakup seluruh manajemen (golongan utama 1 ISCO-08 atau ISCO-88). DSD `SDG_0552_NOC_RT` hanya mencakup manajemen senior dan menengah dengan mengecualikan kelompok 14 ISCO-08 atau kelompok 13 ISCO-88. Metadata `var2003` menyebut posisi manajerial Sakernas lintas lapangan usaha KBLI 2015 tanpa membatasi tingkat jabatan. Karena itu, `SDG_T552_NOC_RT` paling sebanding secara cakupan. Padanan kode jabatan dan metode pengolahannya masih perlu dibuktikan bila hendak mengatribusikan selisih secara pasti. [Metadata ILO/UN SDG 5.5.2](https://unstats.un.org/sdgs/metadata/files/Metadata-05-05-02.pdf)

`SG.GEN.PARL.ZS` memberi konteks keterwakilan perempuan di parlemen nasional dan tetap tersedia di tabel nasional Gold. Tidak ada bukti revisi lintas rilis yang cukup untuk memberi kategori *vintage berbeda* pada snapshot ini.

## 4. Sumber dan Asal Setiap Angka

Seluruh angka pada tabel perbandingan diambil dari `data/gold/tabel_nasional_gold.csv`. Penelusuran dilakukan berdasarkan kombinasi `seri_kode` dan `periode`.

Berikut rincian sumber setiap seri yang digunakan:

| Seri | Sumber | Berkas Raw | Penanda Asal Nasional | Keputusan Terkait |
|---|---|---|---|---|
| `var2003` | BPS | `bps/2026-10-20/sdg5_5_5_2_v2003.csv` | Baris Indonesia BPS (`wilayah_id=9999`) | K-003 |
| `var1360` | BPS | `bps/2026-10-20/sdg5_5_3_1_v1360.csv` | Baris Indonesia BPS (`wilayah_id=9999`) | K-002 |
| `SDG_T552_NOC_RT` | ILOSTAT | `ilostat/2026-10-20/data/DF_SDG_T552_NOC_RT.csv` | Baris nasional Indonesia ILOSTAT (`REF_AREA=IDN`) | K-005, K-018 |
| `SDG_0552_NOC_RT` | ILOSTAT | `ilostat/2026-10-20/data/DF_SDG_0552_NOC_RT.csv` | Baris nasional Indonesia ILOSTAT (`REF_AREA=IDN`) | K-004, K-018 |
| `SP.M18.2024.FE.ZS` | WDI | `wdi/2026-10-20/data/kelompok-07-hal-01.json` | Baris nasional Indonesia WDI (`countryiso3code=IDN`) | K-007 |

Dengan demikian, sumber kedua angka dalam setiap pasangan dapat ditelusuri melalui seri dan periode masing-masing pada tabel Gold. Kolom `_berkas_raw` menunjukkan berkas asal, `asal_nasional` menunjukkan penanda observasi nasional Indonesia, dan `_sha256_raw` dapat digunakan untuk memeriksa identitas berkas sumber.

## 5. Keputusan yang Digunakan dalam Rekonsiliasi

Beberapa keputusan yang menjadi dasar pengolahan dan perbandingan data adalah:

- **K-002 dan K-003:** Penetapan kode indikator dan satuan untuk seri BPS `var1360` dan `var2003`.
- **K-004 dan K-005:** Penetapan kode indikator dan satuan untuk kedua seri ILOSTAT.
- **K-007:** Penetapan kode indikator dan satuan untuk seri WDI `SP.M18.2024.FE.ZS`.
- **K-015:** Pemilihan snapshot Gold berdasarkan tanggal unduh dan prioritas berkas CSV kanonik.
- **K-016:** Pemilihan rincian agregat utama agar data yang masuk ke Gold dapat dibandingkan.
- **K-017:** Pemilihan observasi tahunan sebagai data yang digunakan dalam panel Gold.
- **K-018:** Pemisahan seri ILOSTAT `SDG_0552_NOC_RT` dan `SDG_T552_NOC_RT` karena memiliki cakupan indikator yang berbeda.

Keputusan tersebut dapat diperiksa langsung pada `log-keputusan.csv`.

## 6. Kesimpulan

Hasil rekonsiliasi menghasilkan 10 perbandingan dari tiga pasangan seri pada delapan periode unik. Selisih yang ditemukan menunjukkan bahwa angka antar-sumber tidak selalu sama, baik karena perbedaan definisi, cakupan, maupun metode pengukuran. Terdapat pula satu selisih yang penyebab khususnya belum dapat dipastikan, yaitu perbandingan pada 2016.

Median selisih bertanda (BPS dikurangi pembanding) dari 10 baris berpasangan adalah **+0,264 pp**. Metrik Sprint 1 `periode_beririsan` dipertahankan saat menulis ulang berkas hasil:

```sh
python -m src.common.hasil 124450082 pasangan_rekonsiliasi=3 periode_beririsan=8 selisih_median=0.264
```

Seluruh nilai tetap dipertahankan sesuai sumber aslinya tanpa melakukan penyesuaian manual. Pemisahan seri dan pencatatan asal data dilakukan agar setiap angka dapat ditelusuri kembali ke tabel Gold dan keputusan pengolahan yang mendasarinya.

## 7. Berkas Pendukung

- `data/gold/tabel_nasional_gold.csv` – data nasional Gold yang menjadi dasar perbandingan.
- `log-keputusan.csv` – catatan keputusan pengolahan dan rekonsiliasi data.
- `reports/tim.md` – draf utama bagian Integrasi dan Rekonsiliasi.
