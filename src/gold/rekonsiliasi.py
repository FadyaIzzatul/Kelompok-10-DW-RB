"""Persiapan tahap 6 untuk snapshot Kasus 10."""

from pathlib import Path

import pandas as pd

from src.common.manifest import periksa
from src.ekstraksi import baca_bps, baca_ilostat, baca_wdi

PASANGAN = (
    ("var2003", "SDG_T552_NOC_RT"),
    ("var2003", "SDG_0552_NOC_RT"),
    ("var1360", "SP.M18.2024.FE.ZS"),
)
SERI = (
    "var2003", "SDG_T552_NOC_RT", "SDG_0552_NOC_RT",
    "var1360", "SP.M18.2024.FE.ZS", "SG.GEN.PARL.ZS",
)
TUJUAN = Path(__file__).resolve().parents[2] / "data/gold/rekonsiliasi_nasional_kasus10.csv"
NAMA_REKONSILIASI = "rekonsiliasi_berpasangan.csv"
PENJELASAN = {
    PASANGAN[0]: (
        "definisi berbeda",
        "DSD ILO memakai golongan utama 1 ISCO. Metadata BPS menyebut posisi manajerial "
        "Sakernas lintas lapangan usaha KBLI 2015 dan tidak merinci padanan kode jabatan.",
    ),
    PASANGAN[1]: (
        "cakupan berbeda",
        "DSD ILO hanya mencakup manajer senior dan menengah "
        "(tanpa ISCO-08 14 atau ISCO-88 13).",
    ),
    PASANGAN[2]: (
        "metode berbeda",
        "Susenas dan kompilasi UNICEF/DHS memakai ambang sebelum ulang tahun ke-18. "
        "Kerangka survei dan pengolahan estimasi dapat berbeda.",
    ),
}
KATEGORI = frozenset({kategori for kategori, _ in PENJELASAN.values()} | {
    "vintage berbeda", "belum terjelaskan",
})


def rekonsiliasi_gold(nasional):
    """Bandingkan tiap pasangan pada gabungan periode observasi kedua seri."""
    nilai = nasional.pivot(index="periode", columns="seri_kode", values="nilai")
    hasil = []
    for utama, pembanding in PASANGAN:
        pasangan = nilai.reindex(columns=[utama, pembanding]).dropna(how="all")
        pasangan.columns = ["nilai_utama", "nilai_pembanding"]
        pasangan = pasangan.reset_index().assign(seri_utama=utama, seri_pembanding=pembanding)
        berpasangan = pasangan[["nilai_utama", "nilai_pembanding"]].notna().all(axis=1)
        pasangan["selisih_pp"] = (pasangan["nilai_utama"] - pasangan["nilai_pembanding"]).round(3)
        pasangan["kategori"] = None
        pasangan["catatan"] = None
        kategori, catatan = PENJELASAN[utama, pembanding]
        pasangan.loc[berpasangan, "kategori"] = kategori
        pasangan.loc[berpasangan, "catatan"] = catatan
        if (utama, pembanding) == PASANGAN[0]:
            patahan = berpasangan & pasangan["periode"].eq("2021")
            pasangan.loc[patahan, "kategori"] = "metode berbeda"
            pasangan.loc[patahan, "catatan"] = (
                "OBS_STATUS=B dan NOTE_INDICATOR ILO menandai revisi metodologi pada 2021."
            )
            anomali = berpasangan & pasangan["periode"].eq("2016")
            pasangan.loc[anomali, "kategori"] = "belum terjelaskan"
            pasangan.loc[anomali, "catatan"] = (
                "Dugaan: gelombang Sakernas, pengodean jabatan, atau bobot mikrodata berbeda. "
                "CSV BPS mencatat 23,60 dan CSV ILO 44,780 dengan NOTE_SOURCE pengolahan mikrodata "
                "LFS, tanpa OBS_STATUS atau NOTE_INDICATOR pada 2016. DSD tidak merinci gelombang "
                "atau bobot tahun itu. ILO 2015 dan 2017 masing-masing 22,379 dan 27,459."
            )
        hasil.append(pasangan)
    return pd.concat(hasil, ignore_index=True)[[
        "periode", "seri_utama", "seri_pembanding", "nilai_utama",
        "nilai_pembanding", "selisih_pp", "kategori", "catatan",
    ]]


def tabel_nasional(mentah):
    """Susun observasi nasional tahunan dengan satu nilai per periode dan seri."""
    observasi = {}
    for kode in ("var2003", "var1360"):
        bps = mentah[f"{kode}_csv"]
        nasional = bps.loc[
            bps["wilayah_id"].astype(str).eq("9999")
            & bps["turvar_id"].astype(str).eq("0")
            & bps["periode_id"].astype(str).eq("0")
        ]
        observasi[kode] = nasional.set_index("tahun")["nilai"]

    for kode, ukuran in (
        ("SDG_T552_NOC_RT", "SDG_T552_RT"),
        ("SDG_0552_NOC_RT", "SDG_0552_RT"),
    ):
        ilo = mentah[f"{kode}_data"]
        nasional = ilo.loc[
            ilo["REF_AREA"].eq("IDN")
            & ilo["FREQ"].eq("A")
            & ilo["MEASURE"].eq(ukuran)
            & ilo["UNIT_MEASURE"].eq("PT")
            & ilo["UNIT_MULT"].astype(str).eq("0")
            & ilo["SOURCE"].eq("LFS - National Labour Force Survey")
        ]
        observasi[kode] = nasional.set_index("TIME_PERIOD")["OBS_VALUE"]

    wdi = pd.concat([mentah["kelompok_05"], mentah["kelompok_07"]])
    for kode in ("SP.M18.2024.FE.ZS", "SG.GEN.PARL.ZS"):
        nasional = wdi.loc[wdi["countryiso3code"].eq("IDN") & wdi["indicator_id"].eq(kode)]
        observasi[kode] = nasional.set_index("tahun")["nilai"]

    for kode, nilai in observasi.items():
        nilai = pd.to_numeric(nilai.replace("", None)).dropna()
        nilai.index = nilai.index.astype(int)
        if nilai.empty or nilai.index.has_duplicates:
            raise ValueError(f"Observasi nasional kosong atau periode duplikat: {kode}")
        observasi[kode] = nilai

    return pd.DataFrame(observasi, columns=SERI).sort_index().rename_axis("periode")


def main():
    _, salah = periksa()
    if salah:
        raise SystemExit("Snapshot tidak cocok dengan MANIFEST.csv. Jalankan ulang unduh_data.py.")

    tabel = tabel_nasional({**baca_bps(), **baca_ilostat(), **baca_wdi()})
    tabel.to_csv(TUJUAN, lineterminator="\n")
    tahun_beririsan = set()
    for kiri, kanan in PASANGAN:
        tahun = tabel[[kiri, kanan]].dropna().index.tolist()
        tahun_beririsan.update(tahun)
        print(f"{kiri} / {kanan}: {tahun}")
    print(f"pasangan_rekonsiliasi={len(PASANGAN)} periode_beririsan={len(tahun_beririsan)}")


if __name__ == "__main__":
    main()
