# Dashboard Kemiskinan Indonesia 2022-2024

## Struktur

- `app.py`: aplikasi Streamlit utama.
- `utils.py`: pemuatan, validasi, ringkasan, dan korelasi data.
- `fitur_tambahan.py`: peta choropleth berbasis PyDeck dan GeoJSON.
- `style.css`: stylesheet lama yang dipertahankan; aksen merah di header dihapus.
- `data/data_dashboard_2022_2024.csv`: dataset 38 provinsi x 3 tahun.
- `data/geo/`: tempatkan `indonesia_provinsi_bersih.geojson` di sini untuk mengaktifkan peta.

## Menjalankan

```bash
pip install -r requirements.txt
streamlit run app.py
```

## Format CSV untuk unggah

Kolom wajib: `tahun`, `provinsi`, `kemiskinan_maret`, `ipm`, `tpt_agustus`, `rls_25plus`.
Kolom `status_wilayah` dan `catatan` opsional. Nilai kosong/NA akan diperlakukan sebagai data tidak tersedia.

Fitur unggah CSV hanya mengganti data pada sesi Streamlit yang sedang aktif. File yang diunggah melalui `st.file_uploader` tidak disimpan permanen di server dan akan hilang ketika sesi berakhir atau aplikasi dimulai ulang. Untuk penyimpanan permanen, aplikasi perlu dihubungkan ke database atau object storage.

## Catatan metodologis

- Kemiskinan: Maret setiap tahun.
- TPT: Agustus setiap tahun.
- IPM: indeks pembangunan manusia tahunan.
- RLS: komponen pendidikan IPM, penduduk usia 25 tahun ke atas.
- Baris provinsi pemekaran yang belum mempunyai angka historis terpisah ditandai kosong/NA, bukan nol atau hasil estimasi.
- Data Papua untuk 2022-2023 pada indikator yang tersedia masih merujuk pada cakupan wilayah sebelum pemekaran. Perbandingan Papua sebelum dan sesudah pemekaran harus dibaca dengan hati-hati.
- Rata-rata pada kartu dashboard adalah rata-rata sederhana dari provinsi dengan nilai tersedia, bukan angka nasional resmi BPS.
- Korelasi tidak menunjukkan sebab-akibat.

## Sumber utama

Rincian judul publikasi dan tabel sumber disimpan di `SUMBER_DATA.md`.
