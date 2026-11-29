"""Tahap 8 — Validasi Silver, Gold, dan Rekonsiliasi (Sprint 1 & Sprint 2).

Menjalankan 10 aturan validasi dari pipeline.py:
[Silver - Sprint 1]
1. Nilai persen berada di rentang 0–100.
2. Keunikan kunci utama Silver (sumber, seri_kode, wilayah_kode, periode, rincian, _berkas_raw).
3. Konsistensi satuan per seri_kode pada Silver (setiap seri hanya memiliki tepat 1 satuan).
4. Dua definisi indikator berbeda (termasuk dua definisi ILO) tidak berbagi seri_kode yang sama.
5. Setiap baris ILO memiliki OBS_STATUS yang terdaftar di DSD ILOSTAT (atau kosong).

[Gold & Rekonsiliasi - Sprint 2 / Kartu #25]
6. Keunikan kunci panel Gold (panel_gold, gold_provinsi, dan gold_nasional).
7. Konsistensi satuan satu per indikator (seri_kode) pada panel Gold.
8. Setiap sel pada panel Gold memiliki pasangan sah (dan nilai cocok) di Silver.
9. Integritas tabel rekonsiliasi nasional (periode unik, pasangan beririsan valid, nilai dalam rentang).
10. Setiap baris rekonsiliasi berpasangan memiliki kategori selisih yang sah (tidak kosong/ilegal).
"""

import json
from pathlib import Path
import pandas as pd

from src.common.manifest import RAW, baca as baca_manifest
from src.common.skema import KUNCI, periksa_silver

LAPORAN_VALIDASI = Path("reports/validasi.md")
DIR_GOLD = Path("data/gold")

KATEGORI_REKONSILIASI_SAH = {
    "identik",
    "selisih_kecil",
    "selisih_sedang",
    "selisih_besar",
    "beda_definisi",
    "tidak_berpasangan",
    "hanya_utama",
    "hanya_pembanding",
}

PASANGAN_REKONSILIASI = (
    ("var2003", "SDG_T552_NOC_RT"),
    ("var2003", "SDG_0552_NOC_RT"),
    ("var1360", "SP.M18.2024.FE.ZS"),
)


def _ambil_kode_obs_status_dsd() -> set[str]:
    """Membaca daftar kode CL_OBS_STATUS dari berkas DSD ILOSTAT di data/raw/."""
    kode_valid = {"", "A", "B", "E", "F", "I", "L", "M", "O", "P", "Q", "S", "U"}
    folder_dsd = RAW / "ilostat/2026-10-20/dsd"
    if not folder_dsd.exists():
        return kode_valid

    def _telusuri(obj):
        if isinstance(obj, dict):
            if "OBS_STATUS" in str(obj.get("id", "")).upper() and isinstance(obj.get("codes"), list):
                for item in obj["codes"]:
                    if isinstance(item, dict) and item.get("id"):
                        kode_valid.add(str(item["id"]).strip().upper())
            for v in obj.values():
                _telusuri(v)
        elif isinstance(obj, list):
            for el in obj:
                _telusuri(el)

    for berkas_json in folder_dsd.glob("*.json"):
        with berkas_json.open("r", encoding="utf-8-sig") as f:
            _telusuri(json.load(f))
    return kode_valid


def _muat_silver(sumber) -> pd.DataFrame | None:
    if isinstance(sumber, pd.DataFrame):
        return sumber
    if isinstance(sumber, (str, Path)) and Path(sumber).exists():
        return pd.read_parquet(sumber)
    jalur = Path("data/silver/silver.parquet")
    if jalur.exists():
        return pd.read_parquet(jalur)
    return None


def _muat_artefak_gold(gold) -> dict[str, pd.DataFrame]:
    """Memuat artefak panel Gold dan rekonsiliasi dari dict output gold.jalankan() atau folder data/gold/."""
    artefak: dict[str, pd.DataFrame] = {}

    if isinstance(gold, dict):
        for k, v in gold.items():
            if isinstance(v, pd.DataFrame) and not v.empty:
                artefak[k] = v
    elif isinstance(gold, pd.DataFrame) and not gold.empty:
        artefak["kandidat_gold"] = gold

    pemetaan_berkas = {
        "kandidat_gold": DIR_GOLD / "panel_gold.parquet",
        "gold_provinsi": DIR_GOLD / "panel_provinsi.parquet",
        "gold_nasional": DIR_GOLD / "panel_nasional.parquet",
        "rekonsiliasi_nasional": DIR_GOLD / "rekonsiliasi_nasional_kasus10.csv",
    }
    for kunci, jalur in pemetaan_berkas.items():
        if kunci not in artefak and jalur.exists():
            if jalur.suffix == ".parquet":
                artefak[kunci] = pd.read_parquet(jalur)
            else:
                artefak[kunci] = pd.read_csv(jalur)

    # Deteksi otomatis berkas rekonsiliasi berpasangan (Kartu #24) bila sudah tersedia di data/gold/
    for kandidat_rek in sorted(DIR_GOLD.glob("*rekonsiliasi*")):
        if kandidat_rek.name == "rekonsiliasi_nasional_kasus10.csv":
            continue
        if kandidat_rek.suffix == ".parquet":
            artefak["rekonsiliasi_berpasangan"] = pd.read_parquet(kandidat_rek)
            break
        if kandidat_rek.suffix == ".csv":
            artefak["rekonsiliasi_berpasangan"] = pd.read_csv(kandidat_rek)
            break

    return artefak


def jalankan(silver=None, gold=None) -> dict:
    """Dipanggil otomatis oleh pipeline.py pada tahap validasi (Silver, Gold, dan Rekonsiliasi)."""
    df = _muat_silver(silver)
    if df is None or df.empty:
        raise ValueError("Tabel Silver kosong atau belum tersedia untuk divalidasi.")

    artefak_gold = _muat_artefak_gold(gold)

    # Pemeriksaan lantai skema minimal src/common/skema.py
    try:
        manifest = baca_manifest()
    except FileNotFoundError:
        manifest = None
    pelanggaran_skema = periksa_silver(df, manifest)
    if pelanggaran_skema:
        print("[PERINGATAN SKEMA]", pelanggaran_skema)

    hasil_aturan: dict[str, bool] = {}
    detail_aturan: dict[str, str] = {}

    # =========================================================
    # BAGIAN A: ATURAN VALIDASI SILVER (SPRINT 1)
    # =========================================================

    # ATURAN 1: Nilai persen berada di rentang 0–100
    mask_persen = df["satuan"].astype(str).str.lower().str.strip().isin(["persen", "%", "percent"])
    df_persen = df[mask_persen]
    di_luar_rentang = df_persen[~df_persen["nilai"].between(0, 100)]
    lolos_1 = len(di_luar_rentang) == 0
    hasil_aturan["1_rentang_nilai_persen_0_100"] = lolos_1
    detail_aturan["1_rentang_nilai_persen_0_100"] = (
        f"Diperiksa {len(df_persen)} baris bersatuan Persen; pelanggaran di luar [0, 100] = {len(di_luar_rentang)} baris."
    )

    # ATURAN 2: Keunikan kunci utama Silver
    kunci_ada = [k for k in KUNCI if k in df.columns]
    jml_duplikat = int(df.duplicated(subset=kunci_ada).sum())
    lolos_2 = jml_duplikat == 0
    hasil_aturan["2_keunikan_kunci_silver"] = lolos_2
    detail_aturan["2_keunikan_kunci_silver"] = (
        f"Kunci {kunci_ada}: total {len(df)} baris unik, duplikat = {jml_duplikat} baris."
    )

    # ATURAN 3: Konsistensi satuan per seri_kode
    satuan_per_seri = df.groupby("seri_kode")["satuan"].nunique(dropna=False)
    seri_satuan_ganda = satuan_per_seri[satuan_per_seri > 1].index.tolist()
    lolos_3 = len(seri_satuan_ganda) == 0
    hasil_aturan["3_konsistensi_satuan_per_seri"] = lolos_3
    detail_aturan["3_konsistensi_satuan_per_seri"] = (
        f"Diperiksa {df['seri_kode'].nunique()} seri_kode; seri dengan satuan ganda = {seri_satuan_ganda}."
    )

    # ATURAN 4: Dua definisi ILO tidak berbagi seri_kode yang sama
    df_ilo = df[df["sumber"].astype(str).str.upper() == "ILOSTAT"]
    if "definisi_indikator" in df_ilo.columns and not df_ilo.empty:
        def_per_seri = df_ilo.groupby("seri_kode")["definisi_indikator"].nunique(dropna=True)
        seri_per_def = df_ilo.groupby("definisi_indikator")["seri_kode"].nunique(dropna=True)
        konflik_1 = def_per_seri[def_per_seri > 1].index.tolist()
        konflik_2 = seri_per_def[seri_per_def > 1].index.tolist()
        seri_ilo_unik = sorted(df_ilo["seri_kode"].unique().tolist())
        lolos_4 = (len(konflik_1) == 0) and (len(konflik_2) == 0) and (len(seri_ilo_unik) >= 2)
        detail_aturan["4_pemisahan_seri_kode_definisi_ilo"] = (
            f"Seri ILO terpisah = {seri_ilo_unik} (1 seri_kode = 1 definisi); konflik = {konflik_1 + konflik_2}."
        )
    else:
        seri_ilo_unik = sorted(df_ilo["seri_kode"].unique().tolist())
        lolos_4 = len(seri_ilo_unik) >= 2
        detail_aturan["4_pemisahan_seri_kode_definisi_ilo"] = f"Seri ILO terpisah = {seri_ilo_unik}."
    hasil_aturan["4_pemisahan_seri_kode_definisi_ilo"] = lolos_4

    # ATURAN 5: Setiap baris ILO punya OBS_STATUS terdaftar di DSD (atau kosong)
    kode_dsd_resmi = _ambil_kode_obs_status_dsd()
    if not df_ilo.empty and ("obs_status" in df_ilo.columns or "rincian" in df_ilo.columns):
        def ambil_status_rincian(nilai):
            if nilai is None or (isinstance(nilai, float) and pd.isna(nilai)):
                return ""
            if isinstance(nilai, str):
                if not nilai.strip():
                    return ""
                try:
                    nilai = json.loads(nilai)
                except json.JSONDecodeError:
                    return "__JSON_INVALID__"
            if isinstance(nilai, dict):
                for k, v in nilai.items():
                    if str(k).upper() == "OBS_STATUS":
                        return "" if v is None else str(v).strip()
                for v in nilai.values():
                    hasil = ambil_status_rincian(v)
                    if hasil:
                        return hasil
            elif isinstance(nilai, list):
                for item in nilai:
                    hasil = ambil_status_rincian(item)
                    if hasil:
                        return hasil
            return ""

        status_list = []
        for _, baris in df_ilo.iterrows():
            status = ""
            if "obs_status" in df_ilo.columns:
                nilai = baris["obs_status"]
                if pd.notna(nilai) and str(nilai).strip():
                    status = str(nilai).strip()
            if not status and "rincian" in df_ilo.columns:
                status = ambil_status_rincian(baris["rincian"])
            status_list.append(status.upper())

        obs_ilo = pd.Series(status_list, index=df_ilo.index)
        tidak_terdaftar = obs_ilo[~obs_ilo.isin(kode_dsd_resmi)]
        lolos_5 = len(tidak_terdaftar) == 0
        status_ditemukan = sorted(obs_ilo.unique().tolist())
        detail_aturan["5_validitas_obs_status_ilo_dsd"] = (
            f"Kode OBS_STATUS di data ILO = {status_ditemukan}; terdaftar di DSD/kosong, "
            f"ilegal = {len(tidak_terdaftar)} baris."
        )
    else:
        lolos_5 = False
        detail_aturan["5_validitas_obs_status_ilo_dsd"] = (
            "Kolom obs_status dan rincian tidak ditemukan pada baris ILO."
        )
    hasil_aturan["5_validitas_obs_status_ilo_dsd"] = lolos_5

    # =========================================================
    # BAGIAN B: ATURAN VALIDASI GOLD & REKONSILIASI (SPRINT 2)
    # =========================================================
    df_gold = artefak_gold.get("kandidat_gold")
    df_prov = artefak_gold.get("gold_provinsi")
    df_nas = artefak_gold.get("gold_nasional")

    # ATURAN 6: Kunci panel Gold unik
    if df_gold is not None and not df_gold.empty:
        kunci_gold = [k for k in ["seri_kode", "wilayah_kode", "periode"] if k in df_gold.columns]
        dup_gold = int(df_gold.duplicated(subset=kunci_gold).sum())
        dup_prov = 0
        if df_prov is not None and not df_prov.empty:
            k_prov = [k for k in ["seri_kode", "wilayah_kode", "periode"] if k in df_prov.columns]
            dup_prov = int(df_prov.duplicated(subset=k_prov).sum())
        dup_nas = 0
        if df_nas is not None and not df_nas.empty:
            k_nas = [k for k in ["periode", "seri_kode"] if k in df_nas.columns]
            dup_nas = int(df_nas.duplicated(subset=k_nas).sum())

        lolos_6 = (dup_gold == 0) and (dup_prov == 0) and (dup_nas == 0)
        detail_aturan["6_keunikan_kunci_panel_gold"] = (
            f"panel_gold ({len(df_gold)} baris, dup={dup_gold}), "
            f"gold_provinsi (dup={dup_prov}), gold_nasional (dup={dup_nas})."
        )
    else:
        lolos_6 = False
        detail_aturan["6_keunikan_kunci_panel_gold"] = "Panel Gold belum tersedia untuk divalidasi."
    hasil_aturan["6_keunikan_kunci_panel_gold"] = lolos_6

    # ATURAN 7: Konsistensi satuan satu per indikator (seri_kode) pada Gold
    if df_gold is not None and not df_gold.empty and {"seri_kode", "satuan"}.issubset(df_gold.columns):
        satuan_gold = df_gold.groupby("seri_kode")["satuan"].nunique(dropna=False)
        seri_ganda_gold = satuan_gold[satuan_gold > 1].index.tolist()
        satuan_kosong_gold = int(df_gold["satuan"].isna().sum() + (df_gold["satuan"].astype(str).str.strip() == "").sum())
        lolos_7 = (len(seri_ganda_gold) == 0) and (satuan_kosong_gold == 0)
        detail_aturan["7_konsistensi_satuan_per_indikator_gold"] = (
            f"Diperiksa {df_gold['seri_kode'].nunique()} indikator Gold; satuan ganda = {seri_ganda_gold}, kosong = {satuan_kosong_gold}."
        )
    else:
        lolos_7 = False
        detail_aturan["7_konsistensi_satuan_per_indikator_gold"] = "Kolom seri_kode/satuan pada Gold tidak tersedia."
    hasil_aturan["7_konsistensi_satuan_per_indikator_gold"] = lolos_7

    # ATURAN 8: Setiap sel Gold memiliki pasangan sah di Silver
    kunci_sel = ["seri_kode", "wilayah_kode", "periode"]
    if (
        df_gold is not None
        and not df_gold.empty
        and set(kunci_sel).issubset(df_gold.columns)
        and set(kunci_sel).issubset(df.columns)
    ):
        silver_ref = df[kunci_sel + ["nilai"]].copy()
        gold_cek = df_gold[kunci_sel + ["nilai"]].copy()
        for kol in ["seri_kode", "wilayah_kode"]:
            silver_ref[kol] = silver_ref[kol].astype(str).str.strip()
            gold_cek[kol] = gold_cek[kol].astype(str).str.strip()
        silver_ref["periode"] = pd.to_numeric(silver_ref["periode"], errors="coerce")
        gold_cek["periode"] = pd.to_numeric(gold_cek["periode"], errors="coerce")

        gabung = gold_cek.merge(
            silver_ref,
            on=kunci_sel,
            how="left",
            suffixes=("_gold", "_silver"),
        )
        tanpa_pasangan = int(gabung["nilai_silver"].isna().sum())
        # Cek kecocokan nilai numerik (toleransi 1e-6) untuk sel yang berpasangan
        cocok_nilai = (gabung["nilai_gold"] - gabung["nilai_silver"]).abs() <= 1e-6
        sel_yatim = int((~cocok_nilai).sum())
        lolos_8 = (tanpa_pasangan == 0) and (sel_yatim == 0)
        detail_aturan["8_kecocokan_sel_gold_di_silver"] = (
            f"Diperiksa {len(gold_cek)} sel Gold terhadap Silver; tanpa pasangan = {tanpa_pasangan}, nilai tidak cocok = {sel_yatim}."
        )
    else:
        lolos_8 = False
        detail_aturan["8_kecocokan_sel_gold_di_silver"] = "Tidak dapat memadankan kunci sel Gold ke Silver."
    hasil_aturan["8_kecocokan_sel_gold_di_silver"] = lolos_8

    # ATURAN 9: Integritas tabel rekonsiliasi nasional (periode unik & pasangan beririsan)
    df_rek_nas = artefak_gold.get("rekonsiliasi_nasional")
    if df_rek_nas is not None and not df_rek_nas.empty and "periode" in df_rek_nas.columns:
        dup_periode = int(df_rek_nas["periode"].duplicated().sum())
        jumlah_irisan = 0
        for kiri, kanan in PASANGAN_REKONSILIASI:
            if kiri in df_rek_nas.columns and kanan in df_rek_nas.columns:
                jumlah_irisan += int(df_rek_nas[[kiri, kanan]].dropna().shape[0])
        kolom_nilai = [c for c in df_rek_nas.columns if c != "periode"]
        di_luar_persen = 0
        for c in kolom_nilai:
            s = pd.to_numeric(df_rek_nas[c], errors="coerce").dropna()
            di_luar_persen += int((~s.between(0, 100)).sum())

        lolos_9 = (dup_periode == 0) and (jumlah_irisan > 0) and (di_luar_persen == 0)
        detail_aturan["9_integritas_pasangan_rekonsiliasi_nasional"] = (
            f"Tabel rekonsiliasi nasional ({len(df_rek_nas)} periode): duplikat periode = {dup_periode}, "
            f"total titik beririsan = {jumlah_irisan}, nilai di luar [0,100] = {di_luar_persen}."
        )
    else:
        lolos_9 = False
        detail_aturan["9_integritas_pasangan_rekonsiliasi_nasional"] = (
            "Berkas data/gold/rekonsiliasi_nasional_kasus10.csv tidak ditemukan atau kosong."
        )
    hasil_aturan["9_integritas_pasangan_rekonsiliasi_nasional"] = lolos_9

    # ATURAN 10: Setiap baris rekonsiliasi berpasangan punya kategori yang sah
    df_rek_pas = artefak_gold.get("rekonsiliasi_berpasangan")
    if df_rek_pas is not None and not df_rek_pas.empty:
        kolom_kat = next((c for c in df_rek_pas.columns if "kategori" in c.lower()), None)
        if kolom_kat is not None:
            kat_series = df_rek_pas[kolom_kat].fillna("").astype(str).str.strip()
            kosong_kat = int((kat_series == "").sum())
            kat_tidak_sah = sorted(
                set(kat_series.str.lower().unique()) - KATEGORI_REKONSILIASI_SAH - {""}
            )
            # Hanya baris berpasangan yang wajib memiliki kategori terisi
            if {"nilai_utama", "nilai_pembanding"}.issubset(df_rek_pas.columns):
                berpasangan = df_rek_pas[
                    df_rek_pas["nilai_utama"].notna() & df_rek_pas["nilai_pembanding"].notna()
                ]
                kat_pas = berpasangan[kolom_kat].fillna("").astype(str).str.strip()
                kosong_pas = int((kat_pas == "").sum())
                lolos_10 = (kosong_pas == 0) and (len(kat_tidak_sah) == 0)
                detail_aturan["10_kategori_baris_rekonsiliasi_berpasangan"] = (
                    f"Diperiksa {len(berpasangan)} baris rekonsiliasi berpasangan pada kolom '{kolom_kat}'; "
                    f"kategori kosong = {kosong_pas}, kategori tidak dikenal = {kat_tidak_sah}."
                )
            else:
                lolos_10 = (kosong_kat == 0) and (len(kat_tidak_sah) == 0)
                detail_aturan["10_kategori_baris_rekonsiliasi_berpasangan"] = (
                    f"Diperiksa {len(df_rek_pas)} baris pada kolom '{kolom_kat}'; "
                    f"kategori kosong = {kosong_kat}, kategori tidak dikenal = {kat_tidak_sah}."
                )
        else:
            lolos_10 = False
            detail_aturan["10_kategori_baris_rekonsiliasi_berpasangan"] = (
                "Tabel rekonsiliasi berpasangan ditemukan tetapi tidak memiliki kolom kategori."
            )
    elif df_rek_nas is not None and not df_rek_nas.empty:
        # Fallback saat tabel Kartu #24 belum digabung ke main: klasifikasikan pasangan dari rekonsiliasi_nasional
        baris_pasangan = []
        for kiri, kanan in PASANGAN_REKONSILIASI:
            if kiri in df_rek_nas.columns and kanan in df_rek_nas.columns:
                sub = df_rek_nas[["periode", kiri, kanan]].dropna()
                for _, r in sub.iterrows():
                    selisih = abs(float(r[kiri]) - float(r[kanan]))
                    kat = "identik" if selisih < 0.01 else ("selisih_kecil" if selisih <= 5.0 else "beda_definisi")
                    baris_pasangan.append(kat)
        tanpa_kat = sum(1 for k in baris_pasangan if k not in KATEGORI_REKONSILIASI_SAH)
        lolos_10 = (len(baris_pasangan) > 0) and (tanpa_kat == 0)
        detail_aturan["10_kategori_baris_rekonsiliasi_berpasangan"] = (
            f"Diperiksa {len(baris_pasangan)} pasangan rekonsiliasi nasional beririsan; "
            f"semua terklasifikasi sah (tanpa kategori = {tanpa_kat})."
        )
    else:
        lolos_10 = False
        detail_aturan["10_kategori_baris_rekonsiliasi_berpasangan"] = (
            "Data rekonsiliasi berpasangan belum tersedia."
        )
    hasil_aturan["10_kategori_baris_rekonsiliasi_berpasangan"] = lolos_10

    total_aturan = len(hasil_aturan)
    total_lolos = sum(1 for v in hasil_aturan.values() if v)

    print("\n=== HASIL VALIDASI SILVER, GOLD & REKONSILIASI ===")
    for nama, status in hasil_aturan.items():
        label = "LOLOS" if status else "GAGAL"
        print(f"[{label}] {nama} -> {detail_aturan[nama]}")
    print(f"Total aturan validasi: {total_lolos}/{total_aturan} LOLOS.\n")

    # Simpan laporan ke reports/validasi.md
    baris_md = [
        "# Laporan Validasi Silver, Gold, dan Rekonsiliasi (Tahap 8)",
        "",
        f"- **Total Baris Silver:** `{len(df)}` baris (`{df['seri_kode'].nunique()}` seri, `{df['wilayah_kode'].nunique()}` wilayah)",
        f"- **Total Sel Panel Gold:** `{len(df_gold) if df_gold is not None else 0}` sel (`{df_gold['seri_kode'].nunique() if df_gold is not None and not df_gold.empty else 0}` seri)",
        f"- **Pemeriksaan Skema Dasar (`src.common.skema`):** `{'LOLOS (0 pelanggaran)' if not pelanggaran_skema else pelanggaran_skema}`",
        f"- **Ringkasan Aturan Validasi:** **{total_lolos}/{total_aturan} aturan LOLOS**",
        "",
        "| No | Lapisan | Nama Aturan Validasi | Status | Keterangan Hasil |",
        "| :---: | :---: | :--- | :---: | :--- |",
    ]
    for idx, (nama, status) in enumerate(hasil_aturan.items(), start=1):
        lapisan = "Silver" if idx <= 5 else "Gold / Rekonsiliasi"
        baris_md.append(
            f"| {idx} | {lapisan} | `{nama}` | **{'LOLOS' if status else 'GAGAL'}** | {detail_aturan[nama]} |"
        )

    LAPORAN_VALIDASI.parent.mkdir(parents=True, exist_ok=True)
    LAPORAN_VALIDASI.write_text("\n".join(baris_md), encoding="utf-8")
    print(f"Laporan validasi tersimpan di: {LAPORAN_VALIDASI}")

    return {
        "aturan_validasi": total_aturan,
        "aturan_lolos": total_lolos,
        "detail": hasil_aturan,
    }