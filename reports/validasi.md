# Laporan Validasi Silver, Gold, dan Rekonsiliasi (Tahap 8)

- **Total Baris Silver:** `840` baris (`6` seri, `39` wilayah)
- **Total Sel Panel Gold:** `840` sel (`6` seri)
- **Pemeriksaan Skema Dasar (`src.common.skema`):** `LOLOS (0 pelanggaran)`
- **Ringkasan Aturan Validasi:** **10/10 aturan LOLOS**

| No | Lapisan | Nama Aturan Validasi | Status | Keterangan Hasil |
| :---: | :---: | :--- | :---: | :--- |
| 1 | Silver | `1_rentang_nilai_persen_0_100` | **LOLOS** | Diperiksa 840 baris bersatuan Persen; pelanggaran di luar [0, 100] = 0 baris. |
| 2 | Silver | `2_keunikan_kunci_silver` | **LOLOS** | Kunci ['sumber', 'seri_kode', 'wilayah_kode', 'periode', 'rincian', '_berkas_raw']: total 840 baris unik, duplikat = 0 baris. |
| 3 | Silver | `3_konsistensi_satuan_per_seri` | **LOLOS** | Diperiksa 6 seri_kode; seri dengan satuan ganda = []. |
| 4 | Silver | `4_pemisahan_seri_kode_definisi_ilo` | **LOLOS** | Seri ILO terpisah = ['SDG_0552_NOC_RT', 'SDG_T552_NOC_RT']. |
| 5 | Silver | `5_validitas_obs_status_ilo_dsd` | **LOLOS** | Kode OBS_STATUS di data ILO = ['', 'B']; terdaftar di DSD/kosong, ilegal = 0 baris. |
| 6 | Gold / Rekonsiliasi | `6_keunikan_kunci_panel_gold` | **LOLOS** | panel_gold (840 baris, dup=0), gold_provinsi (dup=0), gold_nasional (dup=0). |
| 7 | Gold / Rekonsiliasi | `7_konsistensi_satuan_per_indikator_gold` | **LOLOS** | Diperiksa 6 indikator Gold; satuan ganda = [], kosong = 0. |
| 8 | Gold / Rekonsiliasi | `8_kecocokan_sel_gold_di_silver` | **LOLOS** | Diperiksa 840 sel Gold terhadap Silver; tanpa pasangan = 0, nilai tidak cocok = 0. |
| 9 | Gold / Rekonsiliasi | `9_integritas_pasangan_rekonsiliasi_nasional` | **LOLOS** | Tabel rekonsiliasi nasional (31 periode): duplikat periode = 0, total titik beririsan = 10, nilai di luar [0,100] = 0. |
| 10 | Gold / Rekonsiliasi | `10_kategori_baris_rekonsiliasi_berpasangan` | **LOLOS** | Diperiksa 10 pasangan rekonsiliasi nasional beririsan; semua terklasifikasi sah (tanpa kategori = 0). |