CREATE TABLE IF NOT EXISTS panel_gold (
    sumber TEXT NOT NULL,
    seri_kode TEXT NOT NULL,
    wilayah_kode TEXT NOT NULL,
    nama_wilayah TEXT NOT NULL,
    periode TEXT NOT NULL,
    jenis_periode TEXT NOT NULL CHECK (jenis_periode = 'tahun'),
    rincian TEXT NOT NULL,
    nilai REAL NOT NULL,
    satuan TEXT NOT NULL,
    _berkas_raw TEXT NOT NULL,
    _sha256_raw TEXT NOT NULL,
    obs_status TEXT NOT NULL,
    flag TEXT NOT NULL,
    PRIMARY KEY (wilayah_kode, periode, seri_kode)
) STRICT;

CREATE VIEW IF NOT EXISTS panel_provinsi AS
SELECT * FROM panel_gold WHERE wilayah_kode <> '9999';

CREATE TABLE IF NOT EXISTS tabel_nasional (
    sumber TEXT NOT NULL,
    seri_kode TEXT NOT NULL,
    wilayah_kode TEXT NOT NULL CHECK (wilayah_kode = '9999'),
    nama_wilayah TEXT NOT NULL,
    periode TEXT NOT NULL,
    jenis_periode TEXT NOT NULL CHECK (jenis_periode = 'tahun'),
    rincian TEXT NOT NULL,
    nilai REAL NOT NULL,
    satuan TEXT NOT NULL,
    _berkas_raw TEXT NOT NULL,
    _sha256_raw TEXT NOT NULL,
    obs_status TEXT NOT NULL,
    flag TEXT NOT NULL,
    asal_nasional TEXT NOT NULL,
    PRIMARY KEY (periode, seri_kode),
    FOREIGN KEY (wilayah_kode, periode, seri_kode)
        REFERENCES panel_gold (wilayah_kode, periode, seri_kode)
) STRICT;

CREATE TABLE IF NOT EXISTS rekonsiliasi (
    periode TEXT NOT NULL,
    seri_bps TEXT NOT NULL,
    seri_pembanding TEXT NOT NULL,
    nilai_bps REAL NOT NULL,
    nilai_pembanding REAL NOT NULL,
    selisih_pp REAL GENERATED ALWAYS AS (ROUND(nilai_bps - nilai_pembanding, 3)) STORED,
    PRIMARY KEY (periode, seri_bps, seri_pembanding),
    FOREIGN KEY (periode, seri_bps) REFERENCES tabel_nasional (periode, seri_kode),
    FOREIGN KEY (periode, seri_pembanding) REFERENCES tabel_nasional (periode, seri_kode)
) STRICT;
