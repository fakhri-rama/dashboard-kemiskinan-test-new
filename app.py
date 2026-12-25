from pathlib import Path

import pandas as pd
import plotly.express as px
import streamlit as st

from utils import (
    DATA_PATH,
    KOLOM_DATA,
    NAMA,
    WARNA,
    fmt,
    hitung_korelasi,
    interpretasi,
    ke_data_analisis,
    load_default_data,
    load_uploaded_data,
    ringkasan,
)

# =========================================================
# KONFIGURASI DAN TEMA
# =========================================================
st.set_page_config(
    page_title="Dashboard Kemiskinan Indonesia 2022–2024",
    page_icon="📊",
    layout="wide",
)

mode_gelap = st.toggle(
    "Mode Gelap",
    value=False,
    key="toggle_mode_gelap",
)

if mode_gelap:
    warna_bg = "#14202B"
    warna_panel = "#1E2D3A"
    warna_teks = "#F3F6F8"
    warna_sub = "#B8C4CE"
    warna_border = "#3A4B59"
    warna_grafik = "#1F2937"
    template_grafik = "plotly_dark"
else:
    warna_bg = "#F3F5F7"
    warna_panel = "#FFFFFF"
    warna_teks = "#243746"
    warna_sub = "#687783"
    warna_border = "#D8E0E6"
    warna_grafik = "#FFFFFF"
    template_grafik = "plotly_white"

css_path = Path(__file__).parent / "style.css"
if css_path.exists():
    css = css_path.read_text(encoding="utf-8")
    for token, value in {
        "__WARNA_BG__": warna_bg,
        "__WARNA_PANEL__": warna_panel,
        "__WARNA_TEKS__": warna_teks,
        "__WARNA_SUB__": warna_sub,
        "__WARNA_BORDER__": warna_border,
    }.items():
        css = css.replace(token, value)
    st.markdown(f"<style>{css}</style>", unsafe_allow_html=True)


def grafik_tema(fig):
    fig.update_layout(
        template=template_grafik,
        paper_bgcolor=warna_bg,
        plot_bgcolor=warna_grafik,
        font=dict(color=warna_teks),
        title_font=dict(color=warna_teks),
        legend_font=dict(color=warna_teks),
        margin=dict(l=24, r=24, t=64, b=36),
    )
    fig.update_xaxes(
        gridcolor=warna_border,
        zerolinecolor=warna_border,
        tickfont=dict(color=warna_teks),
        title_font=dict(color=warna_teks),
    )
    fig.update_yaxes(
        gridcolor=warna_border,
        zerolinecolor=warna_border,
        tickfont=dict(color=warna_teks),
        title_font=dict(color=warna_teks),
    )
    return fig


def gaya_tabel(frame, precision=2):
    """Menerapkan warna tema dan format angka pada tabel."""
    warna_sel = warna_panel
    warna_font = warna_teks
    warna_garis = warna_border

    return (
        frame.style
        .format(precision=precision, na_rep="—")
        .set_properties(
            **{
                "background-color": warna_sel,
                "color": warna_font,
                "border-color": warna_garis,
            }
        )
        .set_table_styles(
            [
                {
                    "selector": "table",
                    "props": [
                        ("background-color", warna_sel),
                        ("color", warna_font),
                        ("border-collapse", "collapse"),
                    ],
                },
                {
                    "selector": "thead th",
                    "props": [
                        ("background-color", warna_sel),
                        ("color", warna_font),
                        ("border-color", warna_garis),
                        ("font-weight", "700"),
                    ],
                },
                {
                    "selector": "th.col_heading",
                    "props": [
                        ("background-color", warna_sel),
                        ("color", warna_font),
                        ("border-color", warna_garis),
                    ],
                },
                {
                    "selector": "th.row_heading",
                    "props": [
                        ("background-color", warna_sel),
                        ("color", warna_font),
                        ("border-color", warna_garis),
                        ("font-weight", "600"),
                    ],
                },
                {
                    "selector": "th.blank",
                    "props": [
                        ("background-color", warna_sel),
                        ("border-color", warna_garis),
                    ],
                },
                {
                    "selector": "tbody td",
                    "props": [
                        ("background-color", warna_sel),
                        ("color", warna_font),
                        ("border-color", warna_garis),
                    ],
                },
                {
                    "selector": "tbody th",
                    "props": [
                        ("background-color", warna_sel),
                        ("color", warna_font),
                        ("border-color", warna_garis),
                    ],
                },
            ],
            overwrite=False,
        )
    )


def pilih_indikator(label, key=None, index=0):
    """Komponen pilihan indikator yang seragam di seluruh dashboard."""
    return st.selectbox(
        label,
        options=list(NAMA.keys()),
        index=index,
        format_func=lambda item: NAMA[item],
        key=key,
    )


# =========================================================
# DATA MULTI-TAHUN DAN INPUT CSV (FITUR NO. 1 DIPERTAHANKAN)
# =========================================================
try:
    data_default = load_default_data()
except Exception as exc:
    st.error(f"Gagal membaca dataset bawaan: {exc}")
    st.caption(f"Lokasi yang dicari: {DATA_PATH}")
    st.stop()

st.sidebar.header("Filter Data")
st.sidebar.caption("Seri data 2022–2024")
uploaded_file = st.sidebar.file_uploader(
    "Masukkan atau ganti dataset (CSV)",
    type=["csv"],
    help=(
        "CSV harus memiliki kolom tahun, provinsi, kemiskinan_maret, "
        "ipm, tpt_agustus, dan rls_25plus. Data unggahan hanya berlaku "
        "pada sesi aplikasi saat ini."
    ),
)

source_label = "Dataset BPS bawaan"
data_all = data_default
if uploaded_file is not None:
    try:
        data_all = load_uploaded_data(uploaded_file)
        source_label = "CSV unggahan (hanya sesi ini)"
        st.sidebar.success("CSV berhasil dibaca dan lolos validasi.")
    except Exception as exc:
        st.sidebar.error(f"CSV tidak dapat digunakan: {exc}")
        st.sidebar.caption("Aplikasi kembali memakai dataset bawaan.")

available_years = sorted(data_all["tahun"].dropna().astype(int).unique().tolist())
if not available_years:
    st.error("Dataset tidak memiliki tahun yang valid.")
    st.stop()

default_year_index = available_years.index(2024) if 2024 in available_years else len(available_years) - 1
year = st.sidebar.selectbox("Tahun tampilan", available_years, index=default_year_index)

provinsi_list = sorted(
    data_all.loc[data_all["tahun"] == year, "provinsi"].dropna().unique().tolist()
)
selected_province = st.sidebar.selectbox(
    "Provinsi untuk sorotan",
    ["Semua provinsi"] + provinsi_list,
)

# Analisis menggunakan alias kolom konsisten: kemiskinan, ipm, tpt, rls.
data_analisis_all = ke_data_analisis(data_all)
data_analisis_year = data_analisis_all[
    data_analisis_all["tahun"] == year
].copy()

if selected_province != "Semua provinsi":
    data_analisis_focus = data_analisis_year[
        data_analisis_year["provinsi"] == selected_province
    ].copy()
else:
    data_analisis_focus = data_analisis_year.copy()

# =========================================================
# HEADER DAN PENGENALAN INDIKATOR
# =========================================================
st.markdown(
    f"""
    <div class="header-dashboard">
        <div class="header-label">STATISTIK SOSIAL · INDONESIA 2022–2024</div>
        <h1>Dashboard Kemiskinan Indonesia</h1>
        <p>Eksplorasi kemiskinan, pembangunan manusia, pendidikan,
        dan ketenagakerjaan di 38 provinsi.</p>
        <p>Sumber data: Badan Pusat Statistik (BPS) · Tahun terpilih: {year}</p>
    </div>
    """,
    unsafe_allow_html=True,
)
st.caption(f"Sumber aktif: {source_label}")

st.subheader("Mengenal Indikator")
with st.expander("Penjelasan indikator yang digunakan", expanded=True):
    kiri, kanan = st.columns(2)
    with kiri:
        st.markdown(
            """
            **Penduduk Miskin**  
            Persentase penduduk yang memiliki rata-rata pengeluaran
            per kapita per bulan di bawah garis kemiskinan. Data yang
            ditampilkan menggunakan periode Maret.

            **Indeks Pembangunan Manusia (IPM)**  
            Indikator untuk melihat capaian pembangunan manusia melalui
            tiga dimensi: umur panjang dan hidup sehat, pengetahuan,
            serta standar hidup layak. Nilainya disajikan pada skala indeks.
            """
        )
    with kanan:
        st.markdown(
            """
            **Tingkat Pengangguran Terbuka (TPT)**  
            Persentase penganggur terhadap jumlah angkatan kerja.
            Misalnya TPT 5% berarti sekitar 5 dari setiap 100 orang
            angkatan kerja berstatus penganggur. Data menggunakan periode Agustus.

            **Rata-rata Lama Sekolah (RLS)**  
            Rata-rata jumlah tahun pendidikan formal yang telah ditempuh
            penduduk berusia 25 tahun ke atas. RLS merupakan salah satu
            indikator pada dimensi pengetahuan dalam IPM.
            """
        )
    st.caption(
        "RLS adalah salah satu komponen dimensi pengetahuan dalam IPM, "
        "bukan keseluruhan nilai IPM."
    )

# =========================================================
# KPI
# =========================================================
st.subheader("Ringkasan Indikator")
kpi_cols = st.columns(4)
for col_ui, key in zip(kpi_cols, NAMA):
    ringkas = ringkasan(data_analisis_year, key)
    if selected_province == "Semua provinsi":
        nilai = ringkas["rata"]
        keterangan = f"Rata-rata provinsi tersedia (n={ringkas['n']})"
    else:
        baris = data_analisis_focus
        nilai = None if baris.empty else baris.iloc[0][key]
        keterangan = selected_province
    with col_ui:
        col_ui.metric(NAMA[key], fmt(nilai))
        col_ui.caption(keterangan)

# =========================================================
# TAB
# =========================================================
tab_ringkasan, tab_korelasi, tab_perbandingan, tab_data, tab_tentang = st.tabs(
    ["Ringkasan", "Korelasi", "Perbandingan", "Data", "Tentang Data"]
)

# =========================================================
# TAB RINGKASAN
# =========================================================
with tab_ringkasan:
    st.subheader("Sebaran antarprovinsi")
    metric = pilih_indikator("Pilih indikator")

    chart_data = data_analisis_year[["provinsi", metric]].dropna().copy()
    if selected_province != "Semua provinsi" and not chart_data.empty:
        chart_data["warna"] = chart_data["provinsi"].apply(
            lambda name: "Terpilih" if name == selected_province else "Lainnya"
        )
    else:
        chart_data["warna"] = "Provinsi"

    if chart_data.empty:
        st.info("Belum ada data untuk indikator ini pada tahun terpilih.")
    else:
        # Kunci kategori berdasarkan nilai. Sorotan warna tidak mengubah ranking.
        urutan = chart_data.sort_values(metric, ascending=True, kind="stable")
        daftar_urutan = urutan["provinsi"].tolist()
        fig_rank = px.bar(
            urutan,
            x=metric,
            y="provinsi",
            orientation="h",
            color="warna",
            category_orders={"provinsi": daftar_urutan},
            color_discrete_map={
                "Terpilih": WARNA["sorot"],
                "Lainnya": WARNA["utama"],
                "Provinsi": WARNA["utama"],
            },
            labels={metric: NAMA[metric], "provinsi": "", "warna": ""},
            title=f"{NAMA[metric]} menurut Provinsi, {year}",
            height=max(550, 22 * len(urutan)),
            hover_data={"warna": False},
        )
        fig_rank.update_layout(showlegend=False)
        fig_rank.update_yaxes(
            categoryorder="array",
            categoryarray=daftar_urutan,
        )
        st.plotly_chart(grafik_tema(fig_rank), use_container_width=True)

    st.caption(
        "Urutan batang ditentukan oleh nilai indikator, bukan oleh provinsi "
        "yang dipilih. Warna oranye hanya berfungsi sebagai penanda."
    )

    st.divider()
    st.subheader("Perubahan dari tahun ke tahun")
    trend_metric = st.selectbox(
        "Indikator untuk tren",
        list(NAMA),
        index=0,
        format_func=lambda key: NAMA[key],
        key="trend_metric",
    )

    if selected_province == "Semua provinsi":
        trend = data_analisis_all.groupby("tahun", as_index=False)[trend_metric].mean()
        judul_tren = "Rata-rata sederhana provinsi yang memiliki data"
    else:
        trend = data_analisis_all[
            data_analisis_all["provinsi"] == selected_province
        ][["tahun", trend_metric]].copy()
        judul_tren = selected_province

    trend = trend.dropna(subset=[trend_metric])
    if trend.empty:
        st.info("Belum ada data tren yang dapat ditampilkan.")
    else:
        fig_trend = px.line(
            trend,
            x="tahun",
            y=trend_metric,
            markers=True,
            labels={"tahun": "Tahun", trend_metric: NAMA[trend_metric]},
            title=f"Tren {NAMA[trend_metric]} · {judul_tren}",
        )
        fig_trend.update_xaxes(dtick=1)
        st.plotly_chart(grafik_tema(fig_trend), use_container_width=True)

    st.caption(
        "Rata-rata tren merupakan rata-rata sederhana provinsi yang memiliki "
        "data pada tahun tersebut, bukan angka nasional resmi BPS."
    )

    st.divider()
    st.subheader("Sorotan Kemiskinan")
    ringkas_miskin = ringkasan(data_analisis_year, "kemiskinan")
    if ringkas_miskin["n"] > 0:
        c1, c2, c3 = st.columns(3)
        c1.metric("Rata-rata provinsi tersedia", fmt(ringkas_miskin["rata"], "%"))
        if ringkas_miskin["tertinggi"][0] is not None:
            c2.metric(
                "Tertinggi",
                f"{ringkas_miskin['tertinggi'][0]} · {ringkas_miskin['tertinggi'][1]:.2f}%",
            )
            c3.metric(
                "Terendah",
                f"{ringkas_miskin['terendah'][0]} · {ringkas_miskin['terendah'][1]:.2f}%",
            )
    else:
        st.info("Data kemiskinan Maret belum tersedia pada tahun ini.")
    st.caption(
        "Angka kemiskinan menggunakan Susenas Maret. Rata-rata ini adalah "
        "rata-rata sederhana antarprovinsi yang memiliki data."
    )

    st.divider()
    st.subheader("Peta Kemiskinan Indonesia")
    geo_path = (
        Path(__file__).parent
        / "data"
        / "geo"
        / "indonesia_provinsi_bersih.geojson"
    )
    if geo_path.exists():
        st.info(
            "GeoJSON tersedia, tetapi peta perlu disesuaikan dengan struktur "
            "data multi-tahun sebelum ditampilkan agar nilai tahun tidak tertukar."
        )
    else:
        st.info(
            "Peta belum aktif karena file GeoJSON belum tersedia di "
            "`data/geo/indonesia_provinsi_bersih.geojson`."
        )

# =========================================================
# TAB KORELASI DAN PENJELASAN HEATMAP
# =========================================================
with tab_korelasi:
    st.subheader("Hubungan antarindikator")
    st.write(
        "Heatmap ini membantu melihat apakah dua indikator cenderung "
        "bergerak searah atau berlawanan pada provinsi-provinsi yang diamati."
    )

    indicator_keys = list(NAMA)
    corr_matrix = data_analisis_year[indicator_keys].corr(min_periods=3)
    corr_labels = [NAMA[key] for key in indicator_keys]
    corr_matrix.index = corr_labels
    corr_matrix.columns = corr_labels

    fig_heatmap = px.imshow(
        corr_matrix,
        text_auto=".2f",
        color_continuous_scale="RdBu_r",
        zmin=-1,
        zmax=1,
        aspect="auto",
        title=f"Heatmap Korelasi Pearson · {year}",
        labels={"color": "Korelasi (r)"},
    )
    fig_heatmap.update_layout(
        height=520,
        coloraxis_colorbar=dict(
            title="Korelasi (r)",
            tickvals=[-1, -0.5, 0, 0.5, 1],
        ),
    )
    st.plotly_chart(grafik_tema(fig_heatmap), use_container_width=True)

    # Penjelasan dengan label warna yang sesuai RdBu_r:
    # negatif = biru, mendekati nol = putih, positif = merah.
    c1, c2, c3 = st.columns(3)
    c1.markdown(
        "**Biru: hubungan negatif**  \n"
        "Ketika satu indikator lebih tinggi, indikator lain cenderung lebih rendah."
    )
    c2.markdown(
        "**Putih/pucat: hubungan lemah**  \n"
        "Tidak terlihat pola hubungan linear yang kuat."
    )
    c3.markdown(
        "**Merah: hubungan positif**  \n"
        "Ketika satu indikator lebih tinggi, indikator lain cenderung ikut lebih tinggi."
    )

    with st.expander("Cara membaca angka pada heatmap", expanded=True):
        st.markdown(
            """
            - **Mendekati +1:** hubungan positif semakin kuat.
            - **Mendekati -1:** hubungan negatif semakin kuat.
            - **Mendekati 0:** hubungan linear semakin lemah atau tidak tampak.
            - **Diagonal bernilai 1:** indikator dibandingkan dengan dirinya sendiri.

            **Contoh:** nilai korelasi `+0,80` menunjukkan hubungan positif
            yang kuat. Nilai `-0,80` menunjukkan hubungan negatif yang kuat.
            Nilai `+0,05` menunjukkan hubungan linear yang sangat lemah.

            Korelasi tidak membuktikan bahwa satu indikator menyebabkan
            perubahan indikator lainnya. Hasil juga dipengaruhi jumlah
            provinsi yang memiliki data lengkap.
            """
        )

    # Jumlah observasi yang tersedia pada setiap pasangan indikator.
    valid = data_analisis_year[indicator_keys].notna().astype(int)
    jumlah_pasangan = valid.T.dot(valid)
    jumlah_pasangan.index = corr_labels
    jumlah_pasangan.columns = corr_labels
    with st.expander("Jumlah provinsi yang dihitung pada setiap pasangan indikator"):
        st.dataframe(
            gaya_tabel(jumlah_pasangan, precision=0),
            use_container_width=True,
        )
        st.caption(
            "Jumlah dapat berbeda antar pasangan karena sebagian nilai "
            "tahun/wilayah belum tersedia."
        )

    st.divider()
    st.subheader("Lihat hubungan dua indikator")
    left, right = st.columns(2)
    x = left.selectbox(
        "Indikator sumbu X",
        options=indicator_keys,
        index=1,
        format_func=lambda key: NAMA[key],
    )
    y = right.selectbox(
        "Indikator sumbu Y",
        options=indicator_keys,
        index=0,
        format_func=lambda key: NAMA[key],
    )

    if x == y:
        st.warning("Pilih dua indikator yang berbeda.")
    else:
        r, n = hitung_korelasi(data_analisis_year, x, y)
        scatter_data = data_analisis_year[["provinsi", x, y]].dropna().copy()
        if selected_province != "Semua provinsi" and not scatter_data.empty:
            scatter_data["warna"] = scatter_data["provinsi"].apply(
                lambda name: "Terpilih" if name == selected_province else "Lainnya"
            )
        else:
            scatter_data["warna"] = "Provinsi"

        if not scatter_data.empty:
            fig_scatter = px.scatter(
                scatter_data,
                x=x,
                y=y,
                color="warna",
                hover_name="provinsi",
                color_discrete_map={
                    "Terpilih": WARNA["sorot"],
                    "Lainnya": WARNA["utama"],
                    "Provinsi": WARNA["utama"],
                },
                labels={x: NAMA[x], y: NAMA[y], "warna": ""},
                title=f"{NAMA[y]} terhadap {NAMA[x]} · {year}",
                height=540,
            )
            fig_scatter.update_traces(marker=dict(size=10))
            fig_scatter.update_layout(showlegend=False)
            st.plotly_chart(grafik_tema(fig_scatter), use_container_width=True)

        if r is None:
            st.info(f"Korelasi belum dapat dihitung dengan {n} pasangan data.")
        else:
            st.metric("Koefisien korelasi Pearson (r)", f"{r:.3f}")
            st.write(f"{interpretasi(r)} Jumlah pasangan data: {n} provinsi.")

# =========================================================
# TAB PERBANDINGAN PROVINSI DAN TAHUN (REVISI NO. 3)
# =========================================================
with tab_perbandingan:
    st.subheader("Bandingkan provinsi dan tahun")
    st.write(
        "Pilih indikator, beberapa provinsi, dan tahun yang ingin dibandingkan. "
        "Grafik batang membandingkan nilai antarprovinsi pada setiap tahun, "
        "sedangkan grafik garis memperlihatkan perubahannya dari waktu ke waktu."
    )

    semua_provinsi = sorted(data_all["provinsi"].dropna().unique().tolist())
    pilihan_awal = [
        name for name in ["DI Yogyakarta", "Jawa Tengah", "Jawa Timur"]
        if name in semua_provinsi
    ]

    col_metric, col_years = st.columns([1, 1])
    with col_metric:
        compare_metric = pilih_indikator(
            "Indikator yang dibandingkan",
            key="compare_metric",
        )
    with col_years:
        compare_years = st.multiselect(
            "Pilih tahun",
            available_years,
            default=available_years,
            key="compare_years",
        )

    compare_provinces = st.multiselect(
        "Pilih provinsi (disarankan 2–6 agar grafik mudah dibaca)",
        semua_provinsi,
        default=pilihan_awal,
        key="compare_provinces",
    )

    if not compare_years:
        st.warning("Pilih minimal satu tahun untuk dibandingkan.")
    elif not compare_provinces:
        st.warning("Pilih minimal satu provinsi untuk dibandingkan.")
    else:
        compare_data = data_analisis_all[
            data_analisis_all["tahun"].isin(compare_years)
            & data_analisis_all["provinsi"].isin(compare_provinces)
        ][["tahun", "provinsi", compare_metric]].dropna().copy()

        if compare_data.empty:
            st.info("Tidak ada data untuk kombinasi provinsi, tahun, dan indikator tersebut.")
        else:
            compare_data["tahun_label"] = compare_data["tahun"].astype(str)
            urutan_tahun_label = [str(item) for item in sorted(compare_years)]

            st.markdown("**Perbandingan nilai antarprovinsi pada tiap tahun**")
            fig_compare_bar = px.bar(
                compare_data,
                x="tahun_label",
                y=compare_metric,
                color="provinsi",
                barmode="group",
                category_orders={"tahun_label": urutan_tahun_label},
                labels={
                    "tahun_label": "Tahun",
                    compare_metric: NAMA[compare_metric],
                    "provinsi": "Provinsi",
                },
                title=f"Perbandingan {NAMA[compare_metric]} antarprovinsi",
                hover_data={"tahun": False, "tahun_label": False},
            )
            st.plotly_chart(
                grafik_tema(fig_compare_bar),
                use_container_width=True,
            )

            st.markdown("**Perubahan indikator dari tahun ke tahun**")
            fig_compare_line = px.line(
                compare_data.sort_values("tahun"),
                x="tahun",
                y=compare_metric,
                color="provinsi",
                markers=True,
                labels={
                    "tahun": "Tahun",
                    compare_metric: NAMA[compare_metric],
                    "provinsi": "Provinsi",
                },
                title=f"Tren {NAMA[compare_metric]} pada provinsi terpilih",
            )
            fig_compare_line.update_xaxes(
                dtick=1,
                tickmode="array",
                tickvals=sorted(compare_years),
            )
            st.plotly_chart(
                grafik_tema(fig_compare_line),
                use_container_width=True,
            )

            st.markdown("**Tabel angka untuk perbandingan langsung**")
            pivot_compare = compare_data.pivot(
                index="provinsi",
                columns="tahun",
                values=compare_metric,
            ).reindex(
                index=compare_provinces,
                columns=sorted(compare_years),
            )
            pivot_compare.columns = [str(col) for col in pivot_compare.columns]
            st.dataframe(
                gaya_tabel(pivot_compare),
                use_container_width=True,
            )

            st.download_button(
                "Unduh hasil perbandingan (CSV)",
                data=compare_data[
                    ["tahun", "provinsi", compare_metric]
                ].to_csv(index=False).encode("utf-8-sig"),
                file_name=f"perbandingan_{compare_metric}.csv",
                mime="text/csv",
            )

            jumlah_kosong = (
                len(compare_years) * len(compare_provinces) - len(compare_data)
            )
            if jumlah_kosong > 0:
                st.caption(
                    f"Ada {jumlah_kosong} kombinasi provinsi-tahun tanpa nilai "
                    "yang tersedia. Nilai kosong tidak dianggap nol dan tidak "
                    "diisi dengan estimasi."
                )

    st.info(
        "Catatan perbandingan: data beberapa provinsi di Papua pada tahun "
        "sebelum pemekaran tidak selalu sebanding dengan batas wilayah "
        "provinsi pada 2024. Periksa kolom catatan dan status wilayah pada tab Data."
    )

# =========================================================
# TAB DATA
# =========================================================
with tab_data:
    st.subheader(f"Data Provinsi · {year}")
    pencarian = st.text_input("Cari provinsi", key="cari_provinsi")
    tabel = data_all[data_all["tahun"] == year].copy()

    if pencarian:
        tabel = tabel[
            tabel["provinsi"].str.contains(
                pencarian,
                case=False,
                na=False,
            )
        ]

    kolom_tampil = [
        "provinsi",
        "kemiskinan_maret",
        "ipm",
        "tpt_agustus",
        "rls_25plus",
        "status_wilayah",
        "catatan",
    ]
    tabel_tampil = tabel[kolom_tampil].rename(
        columns={
            "kemiskinan_maret": NAMA["kemiskinan"],
            "ipm": NAMA["ipm"],
            "tpt_agustus": NAMA["tpt"],
            "rls_25plus": NAMA["rls"],
        }
    )
    # Pembulatan hanya untuk tampilan tabel, bukan untuk dataset atau CSV unduhan.
    kolom_numerik_tampilan = [
        NAMA["kemiskinan"],
        NAMA["ipm"],
        NAMA["tpt"],
        NAMA["rls"],
    ]
    tabel_tampil[kolom_numerik_tampilan] = (
        tabel_tampil[kolom_numerik_tampilan].round(2)
    )
    st.dataframe(
        gaya_tabel(tabel_tampil),
        hide_index=True,
        use_container_width=True,
    )

    st.download_button(
        "Unduh data tahun terpilih (CSV)",
        data=tabel.to_csv(index=False).encode("utf-8-sig"),
        file_name=f"data_kemiskinan_{year}.csv",
        mime="text/csv",
    )
    st.download_button(
        "Unduh seluruh seri multi-tahun (CSV)",
        data=data_all.to_csv(index=False).encode("utf-8-sig"),
        file_name="data_dashboard_2022_2024.csv",
        mime="text/csv",
    )
    st.caption(
        "Nilai kosong berarti data belum tersedia atau belum dapat dibandingkan "
        "pada batas provinsi saat itu; bukan nol."
    )

# =========================================================
# TAB TENTANG DATA
# =========================================================
with tab_tentang:
    st.subheader("Tentang Data dan Metodologi")
    st.markdown(
        """
        **Sumber:** Badan Pusat Statistik (BPS), publikasi statistik provinsi
        dan publikasi Indeks Pembangunan Manusia.

        **Periode indikator:**
        - **Kemiskinan:** Maret, berdasarkan Susenas.
        - **TPT:** Agustus, berdasarkan Sakernas.
        - **IPM:** tahunan.
        - **RLS:** rata-rata lama sekolah penduduk berusia 25 tahun ke atas.

        **Catatan metodologis:**
        - Dataset disusun dalam format provinsi dan tahun. Data yang belum
          tersedia dibiarkan kosong/NA, bukan nol dan bukan hasil estimasi.
        - Sebagian data tahun 2022 masih mengikuti cakupan wilayah sebelum
          pemekaran provinsi di Tanah Papua. Hal tersebut perlu diperhatikan
          ketika membandingkan antarwaktu.
        - Rata-rata yang ditampilkan pada dashboard adalah rata-rata sederhana
          dari provinsi yang memiliki data, bukan angka nasional resmi BPS.
        - Korelasi menunjukkan hubungan statistik, bukan hubungan sebab-akibat.
        - CSV yang diunggah hanya berlaku pada sesi aplikasi saat ini. Dataset
          bawaan tidak diubah oleh proses unggah.

        Rincian sumber publikasi dan tabel tersedia pada file `SUMBER_DATA.md`.
        """
    )
