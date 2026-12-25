from pathlib import Path
import pandas as pd
import streamlit as st

DATA_PATH = Path(__file__).parent / 'data' / 'data_dashboard_2022_2024.csv'
REQUIRED_COLUMNS = [
    'tahun', 'provinsi', 'kemiskinan_maret', 'ipm', 'tpt_agustus', 'rls_25plus'
]
NUMERIC_COLUMNS = ['tahun', 'kemiskinan_maret', 'ipm', 'tpt_agustus', 'rls_25plus']
NAMA = {
    'kemiskinan_maret': 'Penduduk miskin (Maret, %)',
    'ipm': 'IPM (indeks)',
    'tpt_agustus': 'TPT (Agustus, %)',
    'rls_25plus': 'RLS penduduk 25+ (tahun)',
}
WARNA = {
    'utama': '#2563EB',
    'sorot': '#F97316',
    'netral': '#6B7280',
    'grid': '#E5E7EB',
    'sekuensial': ['#DBEAFE', '#93C5FD', '#3B82F6', '#1D4ED8'],
}


def normalize_dataset(df: pd.DataFrame) -> pd.DataFrame:
    """Validate and normalize the dashboard CSV without inventing missing values."""
    missing = [c for c in REQUIRED_COLUMNS if c not in df.columns]
    if missing:
        raise ValueError('Kolom wajib belum ada: ' + ', '.join(missing))

    out = df.copy()
    for col in NUMERIC_COLUMNS:
        out[col] = pd.to_numeric(out[col], errors='coerce')
    out['tahun'] = out['tahun'].astype('Int64')
    out['provinsi'] = out['provinsi'].astype('string').str.strip()
    if out['provinsi'].isna().any() or (out['provinsi'].str.len() == 0).any():
        raise ValueError('Ada nama provinsi kosong.')
    if out.duplicated(['tahun', 'provinsi']).any():
        raise ValueError('Ada kombinasi tahun dan provinsi yang duplikat.')
    if not out['tahun'].dropna().isin([2022, 2023, 2024]).all():
        raise ValueError('Kolom tahun hanya boleh berisi 2022, 2023, atau 2024.')
    for col in ['status_wilayah', 'catatan']:
        if col not in out.columns:
            out[col] = ''
        out[col] = out[col].fillna('').astype(str)
    return out.sort_values(['tahun', 'provinsi']).reset_index(drop=True)


@st.cache_data(show_spinner=False)
def load_default_data() -> pd.DataFrame:
    if not DATA_PATH.exists():
        raise FileNotFoundError(f'File data tidak ditemukan: {DATA_PATH}')
    return normalize_dataset(pd.read_csv(DATA_PATH))


def load_uploaded_data(uploaded_file) -> pd.DataFrame:
    return normalize_dataset(pd.read_csv(uploaded_file))


def ringkasan(df: pd.DataFrame, kolom: str) -> dict:
    seri = df.set_index('provinsi')[kolom].dropna()
    if seri.empty:
        return {'rata': None, 'tertinggi': None, 'terendah': None, 'n': 0}
    return {
        'rata': float(seri.mean()),
        'tertinggi': (str(seri.idxmax()), float(seri.max())),
        'terendah': (str(seri.idxmin()), float(seri.min())),
        'n': int(seri.size),
    }


def hitung_korelasi(df: pd.DataFrame, x: str, y: str):
    data = df[[x, y]].dropna()
    if len(data) < 2:
        return None, len(data)
    return data[x].corr(data[y]), len(data)


def interpretasi(r):
    if r is None or pd.isna(r):
        return 'Korelasi tidak dapat dihitung dari data yang tersedia.'
    a = abs(r)
    kekuatan = 'sangat lemah' if a < 0.2 else 'lemah' if a < 0.4 else 'sedang' if a < 0.6 else 'kuat' if a < 0.8 else 'sangat kuat'
    arah = 'positif' if r > 0 else 'negatif' if r < 0 else 'tidak memiliki arah'
    return f'Hubungan {kekuatan} dan {arah}.'


def fmt(nilai, suffix=''):
    if pd.isna(nilai):
        return 'NA'
    return f'{float(nilai):.2f}{suffix}'
