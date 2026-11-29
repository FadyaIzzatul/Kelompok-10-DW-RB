"""Simpan satu snapshot Silver dan Gold beserta pasangan rekonsiliasi."""

from contextlib import closing
from pathlib import Path
import sqlite3

from pyarrow.parquet import read_metadata

from src.common.skema import KOLOM
from src.gold import DIR_GOLD
from src.silver import OUTPUT_SILVER
from src.silver.muat_sqlite import ganti_silver, ganti_tabel

BASIS_DATA = Path("data/capstone.sqlite3")
DDL = Path(__file__).with_name("gold.sql")
KOLOM_PANEL = (*KOLOM, "obs_status", "flag")
PARQUET = {
    "silver": OUTPUT_SILVER,
    "panel_gold": DIR_GOLD / "panel_gold.parquet",
    "panel_provinsi": DIR_GOLD / "panel_provinsi.parquet",
    "tabel_nasional": DIR_GOLD / "panel_nasional.parquet",
}


def jalankan(silver, gold, basis_data=BASIS_DATA):
    """Muat seluruh tabel dan verifikasi jumlah baris sebelum commit."""
    panel = gold["kandidat_gold"]
    nasional = gold["gold_nasional"]
    with closing(sqlite3.connect(basis_data)) as koneksi, koneksi:
        koneksi.execute("PRAGMA foreign_keys = ON")
        koneksi.executescript("BEGIN IMMEDIATE;\n" + DDL.read_text(encoding="utf-8"))
        koneksi.execute("DELETE FROM rekonsiliasi")
        koneksi.execute("DELETE FROM tabel_nasional")
        ganti_silver(koneksi, silver)
        ganti_tabel(koneksi, "panel_gold", panel, KOLOM_PANEL)
        ganti_tabel(koneksi, "tabel_nasional", nasional, (*KOLOM_PANEL, "asal_nasional"))
        pasangan = gold["rekonsiliasi_berpasangan"].dropna(subset=["selisih_pp"])
        kolom_pasangan = ["periode", "seri_utama", "seri_pembanding", "nilai_utama", "nilai_pembanding"]
        koneksi.executemany(
            """
            INSERT INTO rekonsiliasi
                (periode, seri_bps, seri_pembanding, nilai_bps, nilai_pembanding)
            VALUES (?, ?, ?, ?, ?)
            """,
            pasangan[kolom_pasangan].itertuples(index=False, name=None),
        )

        jumlah = {}
        for tabel, parquet in PARQUET.items():
            jumlah[tabel] = koneksi.execute(f"SELECT COUNT(*) FROM {tabel}").fetchone()[0]
            jumlah_parquet = read_metadata(parquet).num_rows
            if jumlah[tabel] != jumlah_parquet:
                raise ValueError(f"{tabel}: SQL {jumlah[tabel]} baris, Parquet {jumlah_parquet} baris")
        jumlah["rekonsiliasi"] = koneksi.execute("SELECT COUNT(*) FROM rekonsiliasi").fetchone()[0]

    print(f"SQLite tersimpan di {basis_data}")
    for tabel, banyak in jumlah.items():
        print(f"  {tabel}: {banyak} baris")
    return jumlah
