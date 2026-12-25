# Sumber dan catatan data

Seluruh data disusun dari publikasi/tabel Badan Pusat Statistik (BPS). Nama tabel dan periode dituliskan agar angka dapat ditelusuri.

1. **Kemiskinan Maret 2022-2024** — BPS, *Provinsi Jawa Tengah Dalam Angka 2025*, Tabel 14.11, persentase penduduk miskin menurut provinsi (Susenas Maret). Sumber web yang ditelusuri: tabel BPS melalui `web-api.bps.go.id`, ref `turn353962view0`, `turn658030view0`, dan `turn658030view1`.
2. **IPM 2022-2024** — BPS, *Provinsi Jawa Tengah Dalam Angka 2025*, Tabel 14.5, IPM menurut provinsi; seri 2021-2024. Ref `turn194865view0`, `turn293733view1`, dan `turn293733view2`.
3. **TPT Agustus 2022** — BPS Provinsi Maluku, *Profil Pengangguran Maluku Agustus 2023*, Tabel 3.1, halaman cetak 25, TPT provinsi Agustus 2022 dan 2023. Ref `turn711907view0` dan `turn933301view0`.
4. **TPT Agustus 2023-2024** — BPS, *Provinsi Jawa Tengah Dalam Angka 2025*, Tabel 14.13, TPT menurut provinsi pada kondisi Agustus. Ref `turn293733view0` dan `turn150846view0`.
5. **RLS 25+ tahun 2022** — BPS, *Indeks Pembangunan Manusia Provinsi Sulawesi Selatan 2023*, Lampiran tren UHH, HLS, RLS dan PPP menurut provinsi, 2022-2023. Ref `turn319255search3`.
6. **RLS 25+ tahun 2023-2024** — BPS, *Indeks Pembangunan Manusia Provinsi Sulawesi Selatan 2024*, Lampiran 7, tren UHH, HLS, RLS dan PPP menurut provinsi, 2023-2024. Ref `turn815451view1`, `turn205820view0`, dan `turn815451view0`.

## Catatan kehati-hatian

- Tabel historis sebelum pemekaran Papua dapat memakai cakupan wilayah lama. Di file CSV, empat provinsi hasil pemekaran diberi NA untuk 2022 jika belum tersedia terpisah. Angka Papua pada 2022-2023 diberi keterangan bahwa itu cakupan sebelum pemekaran.
- TPT 2022 bersumber dari tabel 34 provinsi; karena itu empat provinsi hasil pemekaran tidak diisi dengan angka turunan.
- Tahun dan periode pengumpulan indikator tidak sama: kemiskinan memakai Susenas Maret, TPT memakai Sakernas Agustus, sedangkan IPM/RLS tahunan.
- Dataset ini tidak menambahkan angka nasional dengan cara merata-ratakan angka provinsi. Rata-rata dalam aplikasi dihitung dari observasi provinsi yang tersedia dan diberi label rata-rata provinsi.
