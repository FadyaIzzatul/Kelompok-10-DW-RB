# Bukti T-23 — Penyimpanan Silver dan Gold

Sekar Dini Widya Putri · 124450082 · Sprint 2

- DDL mendefinisikan tipe kolom, kunci primer, dan kunci asing yang digunakan oleh pipeline. [DDL Silver](../src/silver/silver.sql) · [DDL Gold dan rekonsiliasi](../src/gold/gold.sql)
- `python pipeline.py` membuat `data/capstone.sqlite3` dan memeriksa jumlah baris SQLite terhadap metadata Parquet sebelum transaksi selesai. [Pipeline](../pipeline.py) · [Pemuat SQLite](../src/gold/muat_sqlite.py)
- JSON mentah dipertahankan sebagai dokumen Bronze untuk menjaga struktur dan metadata asli. SQLite dipilih untuk Silver dan Gold karena mendukung kunci, tipe kolom, transaksi, dan kueri SQL dalam satu berkas lokal. [Laporan tim — Data dan lineage](tim.md#penyimpanan-bronze-silver-dan-gold)

## Keluaran yang diperiksa

| Tabel atau view | `COUNT(*)` SQLite | Baris Parquet | Berkas pembanding |
| --- | ---: | ---: | --- |
| `silver` | 840 | 840 | `data/silver/silver.parquet` |
| `panel_gold` | 840 | 840 | `data/gold/panel_gold.parquet` |
| `panel_provinsi` | 762 | 762 | `data/gold/panel_provinsi.parquet` |
| `tabel_nasional` | 78 | 78 | `data/gold/panel_nasional.parquet` |
| `rekonsiliasi` | 10 | — | Sepuluh baris berpasangan dalam [CSV rekonsiliasi](../data/gold/rekonsiliasi_berpasangan.csv) |

Pemeriksaan pada SQLite 3.50.4 menghasilkan `integrity_check = ok` dan nol pelanggaran `foreign_key_check`. Reproduksi basis data dengan `python pipeline.py`, lalu jalankan kueri berikut pada `data/capstone.sqlite3`. Angka Parquet diambil dari `pyarrow.parquet.read_metadata(...).num_rows`.

```sql
SELECT 'silver', COUNT(*) FROM silver
UNION ALL SELECT 'panel_gold', COUNT(*) FROM panel_gold
UNION ALL SELECT 'panel_provinsi', COUNT(*) FROM panel_provinsi
UNION ALL SELECT 'tabel_nasional', COUNT(*) FROM tabel_nasional
UNION ALL SELECT 'rekonsiliasi', COUNT(*) FROM rekonsiliasi;
PRAGMA integrity_check;
PRAGMA foreign_key_check;
```
