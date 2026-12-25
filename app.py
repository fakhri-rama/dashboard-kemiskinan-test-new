from pathlib import Path
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from utils import (
    DATA_PATH, NAMA, WARNA, fmt, hitung_korelasi,
    interpretasi, load_default_data, load_uploaded_data, ringkasan,
)

st.set_page_config(
    page_title='Dashboard Kemiskinan Indonesia 2022-2024',
    page_icon='📊',
    layout='wide',
    initial_sidebar_state='expanded',
)

# Theme
# Toggle ditempatkan dalam panel yang terlihat jelas di bagian atas.
with st.container():
    mode_gelap = st.toggle('Mode Gelap', value=False, key='toggle_mode_gelap')
if mode_gelap:
    warna_bg = '#14202B'
    warna_panel = '#1E2D3A'
    warna_teks = '#F3F6F8'
    warna_sub = '#B8C4CE'
    warna_border = '#3A4B59'
    warna_grafik = '#1F2937'
    template_grafik = 'plotly_dark'
else:
    warna_bg = '#F3F5F7'
    warna_panel = '#FFFFFF'
    warna_teks = '#243746'
    warna_sub = '#687783'
    warna_border = '#D8E0E6'
    warna_grafik = '#FFFFFF'
    template_grafik = 'plotly_white'

css_path = Path(__file__).parent / 'style.css'
if css_path.exists():
    css = css_path.read_text(encoding='utf-8')
    for key, value in {
        '__WARNA_BG__': warna_bg,
        '__WARNA_PANEL__': warna_panel,
        '__WARNA_TEKS__': warna_teks,
        '__WARNA_SUB__': warna_sub,
        '__WARNA_BORDER__': warna_border,
    }.items():
        css = css.replace(key, value)
    st.markdown(f'<style>{css}</style>', unsafe_allow_html=True)

# Data source: default BPS CSV or uploaded session override.
try:
    data_default = load_default_data()
except Exception as exc:
    st.error(f'Gagal membaca dataset bawaan: {exc}')
    st.stop()

st.sidebar.header('Filter Data')
st.sidebar.caption('Seri data 2022–2024')
uploaded_file = st.sidebar.file_uploader('Ganti dataset (CSV)', type=['csv'], help='CSV harus memiliki kolom tahun, provinsi, kemiskinan_maret, ipm, tpt_agustus, rls_25plus.')

source_label = 'Dataset BPS bawaan'
data_all = data_default
if uploaded_file is not None:
    try:
        data_all = load_uploaded_data(uploaded_file)
        source_label = 'CSV unggahan (hanya sesi ini)'
        st.sidebar.success('CSV berhasil dibaca untuk sesi ini.')
    except Exception as exc:
        st.sidebar.error(f'CSV tidak valid: {exc}')
        st.sidebar.caption('Aplikasi kembali memakai dataset BPS bawaan.')

# Sidebar selectors
available_years = sorted(data_all['tahun'].dropna().astype(int).unique().tolist())
year = st.sidebar.selectbox('Tahun', available_years, index=available_years.index(2024) if 2024 in available_years else len(available_years)-1)
provinsi_list = sorted(data_all.loc[data_all['tahun'] == year, 'provinsi'].dropna().unique().tolist())
selected_province = st.sidebar.selectbox('Provinsi', ['Semua provinsi'] + provinsi_list)

# Header
st.markdown(
    f'''<div class="header-dashboard">
    <div class="header-label">STATISTIK SOSIAL · INDONESIA 2022–2024</div>
    <h1>Dashboard Kemiskinan Indonesia</h1>
    <p>Eksplorasi kemiskinan, pembangunan manusia, pendidikan, dan ketenagakerjaan di 38 provinsi.</p>
    <p>Sumber data: Badan Pusat Statistik (BPS) · Tahun terpilih: {year}</p>
    </div>''',
    unsafe_allow_html=True,
)
st.caption(f'Sumber aktif: {source_label}')

# Selected year slice
df_year = data_all[data_all['tahun'] == year].copy()
if selected_province != 'Semua provinsi':
    df_focus = df_year[df_year['provinsi'] == selected_province].copy()
else:
    df_focus = df_year.copy()


def grafik_tema(fig):
    fig.update_layout(
        template=template_grafik,
        paper_bgcolor=warna_bg,
        plot_bgcolor=warna_grafik,
        font=dict(color=warna_teks),
        title_font=dict(color=warna_teks),
        legend_font=dict(color=warna_teks),
        margin=dict(l=20, r=20, t=60, b=30),
    )
    fig.update_xaxes(gridcolor=warna_border, zerolinecolor=warna_border, tickfont=dict(color=warna_teks), title_font=dict(color=warna_teks))
    fig.update_yaxes(gridcolor=warna_border, zerolinecolor=warna_border, tickfont=dict(color=warna_teks), title_font=dict(color=warna_teks))
    return fig


def one_value(frame, column):
    if frame.empty:
        return None
    return frame.iloc[0][column]


def selected_metric_data(frame, column):
    data = frame[['provinsi', column]].dropna().copy()
    if selected_province != 'Semua provinsi':
        data['warna'] = data['provinsi'].apply(lambda x: 'Terpilih' if x == selected_province else 'Lainnya')
    else:
        data['warna'] = 'Provinsi'
    return data

# KPI
st.subheader('Ringkasan Indikator')
kpi_cols = st.columns(4)
for col_ui, code in zip(kpi_cols, NAMA):
    summary = ringkasan(df_year, code)
    if selected_province == 'Semua provinsi':
        value = summary['rata']
        note = f"Rata-rata provinsi tersedia (n={summary['n']})"
    else:
        value = one_value(df_focus, code)
        note = selected_province
    with col_ui:
        col_ui.metric(NAMA[code], fmt(value))
        col_ui.caption(note)

# Tabs
tab1, tab2, tab3, tab4 = st.tabs(['Ringkasan', 'Korelasi', 'Data', 'Tentang Data'])

with tab1:
    st.subheader('Sebaran antarprovinsi')
    metric = st.selectbox('Pilih indikator', list(NAMA), format_func=lambda k: NAMA[k])
    chart_data = selected_metric_data(df_year, metric)
    if chart_data.empty:
        st.info('Belum ada data yang tersedia untuk indikator ini pada tahun terpilih.')
    else:
        order = chart_data.sort_values(metric, ascending=True)
        fig = px.bar(
            order, x=metric, y='provinsi', orientation='h',
            color='warna',
            color_discrete_map={'Terpilih': WARNA['sorot'], 'Lainnya': WARNA['utama'], 'Provinsi': WARNA['utama']},
            labels={metric: NAMA[metric], 'provinsi': '', 'warna': ''},
            title=f'{NAMA[metric]} menurut Provinsi, {year}',
            height=max(550, 22 * len(order)),
            hover_data={'warna': False},
        )
        fig.update_layout(showlegend=False)
        st.plotly_chart(grafik_tema(fig), use_container_width=True)

    st.divider()
    st.subheader('Perubahan dari tahun ke tahun')
    trend_metric = st.selectbox('Indikator untuk tren', list(NAMA), index=0, format_func=lambda k: NAMA[k], key='trend_metric')
    if selected_province == 'Semua provinsi':
        trend = data_all.groupby('tahun', as_index=False)[trend_metric].mean()
        title = 'Rata-rata sederhana provinsi yang memiliki data'
    else:
        trend = data_all[data_all['provinsi'] == selected_province][['tahun', trend_metric]].copy()
        title = selected_province
    trend = trend.dropna(subset=[trend_metric])
    if len(trend) >= 1:
        fig_trend = px.line(trend, x='tahun', y=trend_metric, markers=True, labels={'tahun': 'Tahun', trend_metric: NAMA[trend_metric]}, title=f'Tren {NAMA[trend_metric]} · {title}')
        fig_trend.update_xaxes(dtick=1)
        st.plotly_chart(grafik_tema(fig_trend), use_container_width=True)
    else:
        st.info('Belum ada rangkaian data yang cukup untuk ditampilkan.')

    # Highest / lowest for poverty when available
    poverty_summary = ringkasan(df_year, 'kemiskinan_maret')
    st.divider()
    st.subheader('Sorotan Kemiskinan')
    if poverty_summary['n']:
        c1, c2, c3 = st.columns(3)
        c1.metric('Rata-rata provinsi tersedia', fmt(poverty_summary['rata'], '%'))
        c2.metric('Tertinggi', f"{poverty_summary['tertinggi'][0]} · {poverty_summary['tertinggi'][1]:.2f}%")
        c3.metric('Terendah', f"{poverty_summary['terendah'][0]} · {poverty_summary['terendah'][1]:.2f}%")
    st.caption('Angka kemiskinan menggunakan Susenas Maret. Rata-rata pada dashboard adalah rata-rata sederhana antarprovinsi, bukan angka nasional BPS.')

    st.divider()
    st.subheader('Peta Kemiskinan Indonesia')
    geo_path = Path(__file__).parent / 'data' / 'geo' / 'indonesia_provinsi_bersih.geojson'
    if geo_path.exists():
        try:
            from fitur_tambahan import peta_kemiskinan
            deck = peta_kemiskinan(df_year, geo_path)
            if deck is not None:
                st.pydeck_chart(deck, use_container_width=True, height=570)
                st.caption(f'Peta menunjukkan kemiskinan Maret {year}. Area abu-abu berarti nilainya belum tersedia.')
            else:
                st.info('Belum ada data untuk peta pada tahun terpilih.')
        except Exception as exc:
            st.warning(f'Peta tidak dapat dimuat: {exc}')
    else:
        st.info('File GeoJSON belum ada pada paket ini. Letakkan `indonesia_provinsi_bersih.geojson` di folder `data/geo/` untuk mengaktifkan peta.')

with tab2:
    st.subheader('Korelasi antarindikator')
    indicators = list(NAMA)
    corr_data = df_year[indicators].corr(min_periods=3)
    corr_labels = [NAMA[k] for k in indicators]
    corr_data.index = corr_labels
    corr_data.columns = corr_labels
    fig_corr = px.imshow(
        corr_data, text_auto='.2f', color_continuous_scale='RdBu_r',
        zmin=-1, zmax=1, aspect='auto', title=f'Korelasi Pearson antarindikator · {year}',
    )
    fig_corr.update_layout(height=500, coloraxis_colorbar_title='r')
    st.plotly_chart(grafik_tema(fig_corr), use_container_width=True)
    st.caption('Korelasi dihitung dari provinsi yang memiliki kedua nilai. Korelasi bukan sebab-akibat; perbedaan cakupan wilayah dan data kosong dapat memengaruhi hasil.')

    st.divider()
    left, right = st.columns(2)
    x = left.selectbox('Sumbu X', indicators, index=1, format_func=lambda k: NAMA[k])
    y = right.selectbox('Sumbu Y', indicators, index=0, format_func=lambda k: NAMA[k])
    if x == y:
        st.warning('Pilih dua indikator yang berbeda.')
    else:
        r, n = hitung_korelasi(df_year, x, y)
        scatter_data = df_year[['provinsi', x, y]].dropna().copy()
        if selected_province != 'Semua provinsi':
            scatter_data['warna'] = scatter_data['provinsi'].apply(lambda p: 'Terpilih' if p == selected_province else 'Lainnya')
        else:
            scatter_data['warna'] = 'Provinsi'
        if not scatter_data.empty:
            fig_scatter = px.scatter(
                scatter_data, x=x, y=y, color='warna', hover_name='provinsi',
                color_discrete_map={'Terpilih': WARNA['sorot'], 'Lainnya': WARNA['utama'], 'Provinsi': WARNA['utama']},
                labels={x: NAMA[x], y: NAMA[y], 'warna': ''},
                title=f'{NAMA[y]} terhadap {NAMA[x]} · {year}', height=540,
            )
            fig_scatter.update_traces(marker=dict(size=10))
            fig_scatter.update_layout(showlegend=False)
            st.plotly_chart(grafik_tema(fig_scatter), use_container_width=True)
        if r is None or pd.isna(r):
            st.info(f'Korelasi belum dapat dihitung (n={n}).')
        else:
            st.metric('Koefisien korelasi Pearson (r)', f'{r:.3f}')
            st.write(f'{interpretasi(r)} (n = {n} provinsi).')

with tab3:
    st.subheader(f'Data Provinsi · {year}')
    search = st.text_input('Cari provinsi')
    table = df_year.copy()
    if search:
        table = table[table['provinsi'].str.contains(search, case=False, na=False)]
    show_cols = ['provinsi', 'kemiskinan_maret', 'ipm', 'tpt_agustus', 'rls_25plus', 'status_wilayah', 'catatan']
    rename_map = {k: NAMA[k] for k in NAMA}
    st.dataframe(table[show_cols].rename(columns=rename_map), hide_index=True, use_container_width=True)
    st.download_button(
        'Unduh data tahun terpilih (CSV)',
        data=table.to_csv(index=False).encode('utf-8-sig'),
        file_name=f'data_kemiskinan_{year}.csv',
        mime='text/csv',
    )
    st.download_button(
        'Unduh seluruh seri 2022–2024 (CSV)',
        data=data_all.to_csv(index=False).encode('utf-8-sig'),
        file_name='data_dashboard_2022_2024.csv',
        mime='text/csv',
    )
    st.caption('Nilai kosong berarti data belum tersedia atau belum dapat dibandingkan pada batas provinsi saat itu; bukan nol.')

with tab4:
    st.subheader('Tentang Data')
    st.markdown('''
**Sumber:** Badan Pusat Statistik (BPS), publikasi statistik provinsi dan publikasi Indeks Pembangunan Manusia.

**Periode yang dipakai:**
- **Kemiskinan:** Maret, berdasarkan Susenas.
- **TPT:** Agustus, berdasarkan Sakernas.
- **IPM:** tahunan.
- **RLS:** komponen IPM untuk penduduk usia 25 tahun ke atas.

**Definisi indikator:**
- **Kemiskinan:** persentase penduduk yang berada di bawah garis kemiskinan.
- **IPM:** indeks pembangunan manusia yang merangkum dimensi kesehatan, pengetahuan, dan standar hidup layak.
- **TPT:** persentase pengangguran terhadap jumlah angkatan kerja.
- **RLS 25+:** rata-rata tahun pendidikan formal yang telah ditempuh penduduk usia 25 tahun ke atas.

**Catatan metodologis:**
- Dataset berbentuk 38 provinsi × 3 tahun (114 baris). Data yang belum tersedia ditulis kosong/NA, bukan nol dan bukan hasil estimasi.
- Beberapa data 2022 masih berada pada cakupan wilayah sebelum pemekaran provinsi di Tanah Papua. Baris Papua pra-pemekaran diberi catatan agar tidak dianggap sepenuhnya sebanding dengan 2024.
- TPT 2022 berasal dari tabel 34 provinsi; empat provinsi hasil pemekaran tidak diisi dengan angka hasil pembagian/estimasi.
- Rata-rata pada dashboard adalah rata-rata sederhana dari provinsi yang memiliki nilai, bukan angka nasional resmi BPS.
- Korelasi menunjukkan hubungan linear, bukan sebab-akibat.

**Unggah data:** CSV yang diunggah hanya berlaku untuk sesi Streamlit saat ini. Untuk menyimpan unggahan secara permanen, aplikasi perlu dihubungkan ke penyimpanan persisten seperti database atau object storage.

Rincian sumber publikasi dan tabel ada pada file `SUMBER_DATA.md` di paket proyek.
''')
