"""Muat satu snapshot Silver Parquet ke tabel silver di SQLite."""

import argparse
from contextlib import closing
from pathlib import Path
import sqlite3

import pandas as pd

from src.common.skema import KOLOM, periksa_silver
from src.silver import OUTPUT_SILVER

DDL = Path(__file__).with_name("silver.sql")
KOLOM_SQL = (*KOLOM, "obs_status", "definisi_indikator")


def muat_silver(parquet, basis_data):
    """Ganti isi tabel secara atomik dan kembalikan jumlah observasi."""
    silver = pd.read_parquet(parquet)
    with closing(sqlite3.connect(basis_data)) as koneksi, koneksi:
        koneksi.execute("BEGIN IMMEDIATE")
        return ganti_silver(koneksi, silver)


def ganti_silver(koneksi, silver):
    """Ganti isi Silver dalam transaksi yang dikelola pemanggil."""
    salah = periksa_silver(silver)
    if salah:
        raise ValueError("Silver tidak valid\n" + "\n".join(salah))

    koneksi.execute(DDL.read_text(encoding="utf-8"))
    return ganti_tabel(koneksi, "silver", silver, KOLOM_SQL)


def ganti_tabel(koneksi, tabel, data, daftar_kolom):
    """Muat DataFrame ke tabel dan kolom yang ditetapkan oleh kode."""
    baris = data.reindex(columns=daftar_kolom).astype(object)
    baris = baris.where(baris.notna(), None)
    kolom = ", ".join(daftar_kolom)
    parameter = ", ".join("?" for _ in daftar_kolom)
    koneksi.execute(f"DELETE FROM {tabel}")
    koneksi.executemany(
        f"INSERT INTO {tabel} ({kolom}) VALUES ({parameter})",
        baris.itertuples(index=False, name=None),
    )
    return len(baris)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--parquet", type=Path, default=OUTPUT_SILVER)
    parser.add_argument("--basis-data", type=Path, default=Path("data/silver/silver.sqlite3"))
    argumen = parser.parse_args()
    try:
        jumlah = muat_silver(argumen.parquet, argumen.basis_data)
    except (ValueError, OSError, sqlite3.Error) as galat:
        parser.exit(1, f"Gagal memuat Silver. {galat}\n")
    print(f"{jumlah} baris Silver dimuat ke {argumen.basis_data}")


if __name__ == "__main__":
    main()
