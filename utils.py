from pathlib import Path

import pandas as pd
import streamlit as st

BASE_DIR = Path(__file__).resolve().parent
DATA_PATH = BASE_DIR / "data" / "data_dashboard_2022_2024.csv"

# Nama indikator analisis internal yang digunakan oleh app.py.
NAMA = {
    "kemiskinan": "Penduduk miskin (Maret, %)",
    "ipm": "IPM (indeks)",
    "tpt": "TPT (Agustus, %)",
    "rls": "RLS penduduk 25+ (tahun)",
}

KOLOM_DATA = {
    "kemiskinan": "kemiskinan_maret",
    "ipm": "ipm",
    "tpt": "tpt_agustus",
    "rls": "rls_25plus",
}

KOLOM_WAJIB = [
    "tahun",
    "provinsi",
    "kemiskinan_maret",
    "ipm",
    "tpt_agustus",
    "rls_25plus",
]
KOLOM_OPSIONAL = [
    "status_wilayah",
    "catatan",
    "sumber_kemiskinan",
    "sumber_ipm",
    "sumber_tpt",
    "sumber_rls_25plus",
]

WARNA = {
    "utama": "#2563EB",
    "sorot": "#F97316",
    "netral": "#6B7280",
    "grid": "#E5E7EB",
    "teks": "#111827",
    "kartu": "#FFFFFF",
    "sekuensial": ["#BFDBFE", "#60A5FA", "#2563EB", "#1E3A8A"],
}


def _validasi_data(frame: pd.DataFrame) -> pd.DataFrame:
    """Validasi struktur CSV dan normalisasi tipe tanpa mengubah nilai data."""
    if not isinstance(frame, pd.DataFrame) or frame.empty:
        raise ValueError("File CSV kosong atau tidak terbaca sebagai tabel.")

    data = frame.copy()
    data.columns = [str(col).strip().lower() for col in data.columns]

    kolom_hilang = [col for col in KOLOM_WAJIB if col not in data.columns]
    if kolom_hilang:
        raise ValueError(
            "Kolom wajib belum lengkap: " + ", ".join(kolom_hilang)
        )

    data["provinsi"] = data["provinsi"].astype("string").str.strip()
    if data["provinsi"].isna().any() or data["provinsi"].eq("").any():
        raise ValueError("Kolom 'provinsi' tidak boleh kosong.")

    tahun_asli = data["tahun"].copy()
    tahun_num = pd.to_numeric(tahun_asli, errors="coerce")
    if tahun_num.isna().any() or (tahun_num % 1 != 0).any():
        raise ValueError("Kolom 'tahun' harus berisi tahun berupa bilangan bulat.")
    data["tahun"] = tahun_num.astype(int)

    kolom_numerik = [
        "kemiskinan_maret",
        "ipm",
        "tpt_agustus",
        "rls_25plus",
    ]
    for kolom in kolom_numerik:
        asli = data[kolom]
        hasil = pd.to_numeric(asli, errors="coerce")
        teks_terisi = asli.notna() & asli.astype(str).str.strip().ne("")
        salah_format = teks_terisi & hasil.isna()
        if salah_format.any():
            raise ValueError(
                f"Kolom '{kolom}' memiliki nilai bukan angka. "
                "Periksa kembali file CSV."
            )
        data[kolom] = hasil

    duplikat = data.duplicated(subset=["tahun", "provinsi"], keep=False)
    if duplikat.any():
        contoh = data.loc[duplikat, ["tahun", "provinsi"]].head(5)
        daftar = ", ".join(
            f"{row.tahun} - {row.provinsi}"
            for row in contoh.itertuples(index=False)
        )
        raise ValueError(
            "Ditemukan kombinasi tahun dan provinsi yang duplikat. "
            f"Contoh: {daftar}"
        )

    # Kolom pendukung boleh kosong/tidak disediakan saat unggah.
    for kolom in KOLOM_OPSIONAL:
        if kolom not in data.columns:
            data[kolom] = ""
        data[kolom] = data[kolom].fillna("").astype(str)

    # Nilai persentase dan indeks IPM berada pada rentang 0–100.
    for kolom in ["kemiskinan_maret", "ipm", "tpt_agustus"]:
        tidak_wajar = data[kolom].notna() & ~data[kolom].between(0, 100)
        if tidak_wajar.any():
            raise ValueError(
                f"Kolom '{kolom}' memiliki nilai di luar rentang 0–100."
            )

    rls_tidak_wajar = data["rls_25plus"].notna() & (data["rls_25plus"] < 0)
    if rls_tidak_wajar.any():
        raise ValueError("Kolom 'rls_25plus' tidak boleh bernilai negatif.")

    data = data.sort_values(
        ["tahun", "provinsi"],
        ascending=[True, True],
        kind="stable",
    ).reset_index(drop=True)
    return data


@st.cache_data(show_spinner=False)
def load_default_data() -> pd.DataFrame:
    """Membaca dataset multi-tahun bawaan dari folder data."""
    if not DATA_PATH.exists():
        raise FileNotFoundError(
            f"Dataset bawaan tidak ditemukan: {DATA_PATH.as_posix()}"
        )
    return _validasi_data(pd.read_csv(DATA_PATH))


def load_uploaded_data(uploaded_file) -> pd.DataFrame:
    """Membaca dan memvalidasi CSV yang diunggah pada sesi Streamlit."""
    uploaded_file.seek(0)
    frame = pd.read_csv(uploaded_file)
    return _validasi_data(frame)


def ke_data_analisis(frame: pd.DataFrame) -> pd.DataFrame:
    """Mengubah nama kolom mentah menjadi nama ringkas untuk analisis."""
    kolom = ["tahun", "provinsi"] + list(KOLOM_DATA.values())
    hasil = frame[kolom].copy()
    hasil = hasil.rename(
        columns={nilai: kunci for kunci, nilai in KOLOM_DATA.items()}
    )
    return hasil


def fmt(nilai, satuan: str = "") -> str:
    """Format nilai numerik dan menangani data kosong."""
    if nilai is None or pd.isna(nilai):
        return "Tidak tersedia"
    return f"{float(nilai):.2f}{satuan}"


def ringkasan(frame: pd.DataFrame, kolom: str) -> dict:
    """Ringkasan nilai provinsi, dengan jumlah observasi yang tersedia."""
    seri = pd.to_numeric(frame[kolom], errors="coerce").dropna()
    if seri.empty:
        return {
            "rata": None,
            "n": 0,
            "tertinggi": (None, None),
            "terendah": (None, None),
        }

    indeks_tertinggi = seri.idxmax()
    indeks_terendah = seri.idxmin()
    if "provinsi" in frame.columns:
        nama_tertinggi = frame.loc[indeks_tertinggi, "provinsi"]
        nama_terendah = frame.loc[indeks_terendah, "provinsi"]
    else:
        nama_tertinggi = str(indeks_tertinggi)
        nama_terendah = str(indeks_terendah)

    return {
        "rata": float(seri.mean()),
        "n": int(seri.count()),
        "tertinggi": (nama_tertinggi, float(seri.loc[indeks_tertinggi])),
        "terendah": (nama_terendah, float(seri.loc[indeks_terendah])),
    }


def hitung_korelasi(frame: pd.DataFrame, x: str, y: str):
    """Menghitung korelasi Pearson dari pasangan observasi yang lengkap."""
    data = frame[[x, y]].apply(pd.to_numeric, errors="coerce").dropna()
    jumlah = len(data)
    if jumlah < 2 or data[x].nunique() < 2 or data[y].nunique() < 2:
        return None, jumlah
    return float(data[x].corr(data[y])), jumlah


def interpretasi(nilai_korelasi) -> str:
    """Interpretasi sederhana koefisien korelasi Pearson."""
    if nilai_korelasi is None or pd.isna(nilai_korelasi):
        return "Hubungan linear belum dapat dihitung dari data yang tersedia."

    kekuatan_abs = abs(float(nilai_korelasi))
    if kekuatan_abs < 0.20:
        kekuatan = "sangat lemah"
    elif kekuatan_abs < 0.40:
        kekuatan = "lemah"
    elif kekuatan_abs < 0.60:
        kekuatan = "sedang"
    elif kekuatan_abs < 0.80:
        kekuatan = "kuat"
    else:
        kekuatan = "sangat kuat"

    if nilai_korelasi > 0:
        arah = "positif"
    elif nilai_korelasi < 0:
        arah = "negatif"
    else:
        arah = "mendekati nol"

    return f"Hubungan {kekuatan} dan {arah}."
