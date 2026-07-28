# Diagnosis Kegagalan & Perbedaan Versi

Rujukan saat ada yang gagal/tidak muncul, atau saat perilaku berbeda antar instalasi.

## Urutan diagnosis

Jangan langsung membaca kode aplikasi:

1. **Bisa ambil token?** Gagal di sini = kredensial atau URL/jaringan; dugaan lain tidak relevan.
2. **Bisa `GetProfilPT`?** Berhasil = token & konektivitas beres.
3. **Prasyaratnya sudah ber-ID Feeder?** Prodi, semester, mata kuliah, kelas — cek dari data, bukan asumsi.
4. **Periode pelaporannya terbuka?** `GetPeriode` untuk prodi & semester terkait.
5. **Payload-nya benar?** Bandingkan dengan `GetDictionary` atau dokumentasi WS bawaan instalasi.
6. **Baru lihat kode aplikasi.**

## Kode error

| error_code | Arti | Tindakan |
|---|---|---|
| `0` | Sukses | — |
| `105` | Token tidak valid/kedaluwarsa | Ambil token baru, ulang sekali |
| `200` / `1209` | Data duplikat (bervariasi antar versi) | Cari ID yang ada lewat `Get*`, simpan, lanjutkan |
| `500` | Kesalahan server / validasi gagal | Baca `error_desc`; biasanya field wajib kosong atau format salah |

Kode lain bervariasi antar versi — `error_desc` satu-satunya keterangan yang bisa diandalkan. Ingat `error_code` bisa berupa string; kalau logika refresh token tak pernah aktif padahal token jelas kedaluwarsa, hampir pasti karena perbandingan ketat terhadap tipe yang salah.

## Gejala → sebab

**"Sinkronisasi tidak jalan, tapi tidak ada error"** — berurutan: (1) worker antrian tidak berjalan; (2) aksi tidak pernah terpanggil (tombol tidak terhubung, guard menghalangi); (3) error tertelan blok catch yang tidak menyimpan apa pun.

**"Sebagian data tidak ikut tersinkron"** — hampir selalu paginasi. Gejala: wilayah tidak lengkap, mahasiswa tertentu tidak ketemu, referensi terasa "hilang sebagian".

**"Berhasil di satu instalasi, gagal di instalasi lain"** — beda versi. Komponen evaluasi & MBKM Flagship hanya ada di 2.3.0+.

**"Data tertulis tapi hilang kemudian"** — kemungkinan dihapus di sisi Feeder oleh operator/proses lain; `GetDataTerhapus` membantu memastikan.

**"Tidak bisa menulis untuk semester lalu"** — periode pelaporan tertutup. Perlu pengajuan pembukaan periode ke Diktiristek/LLDikti; bukan masalah teknis.

## Kegagalan per entitas

**Mahasiswa** — insert biodata ditolak: NISN tidak valid (umumnya 10 digit), NIK kosong/salah, wilayah kurang detail. Error duplikat: orang sudah terdaftar dari PT lain (cari `id_mahasiswa` lewat NIK, jangan buat baru). Riwayat ditolak: `biaya_masuk` 0, periode masuk semester pendek, prodi belum ber-ID Feeder. Tidak bisa hapus biodata: masih punya riwayat. Transaksi akademik gagal: memakai `id_mahasiswa` padahal seharusnya `id_registrasi_mahasiswa`.

**Kelas** — insert ditolak: `id_matkul`/`id_prodi`/`id_semester` belum ada atau salah. Tidak bisa dihapus: masih ada peserta. Tidak muncul saat ditarik: filter salah (cek kutip tunggal) atau semester keliru.

**Dosen pengajar** — dosen belum punya `id_registrasi_dosen` (penugasan di PT ini; diurus di PDDikti Admin/SISTER, bukan di SIAKAD), atau memakai `id_dosen` padahal seharusnya `id_registrasi_dosen`.

**Nilai** — huruf di luar skala nilai prodi; peserta belum terdaftar di kelas atau `id_kelas_kuliah` salah. Komponen evaluasi ditolak: total bobot ≠ 100, `id_jenis_evaluasi` tidak valid, atau instalasi belum 2.3.0.

**AKM** — insert ditolak karena baris (mahasiswa, semester) sudah ada (pakai Update). Mahasiswa dianggap tidak aktif karena AKM semester itu belum dibuat. IPK janggal karena IPS/IPK/SKS tidak konsisten dengan nilai yang dilaporkan.

**Referensi** — wilayah tidak lengkap (paginasi); `id_jenis_evaluasi` tidak ketemu (referensi belum disinkronkan); kode status tidak cocok (beda antar versi — cocokkan berdasarkan nama, jangan hardcode).

## Kegagalan yang tidak memunculkan error

Paling berbahaya karena lolos pengujian:

1. **Data terpotong karena paginasi** — tanpa error, hanya baris hilang.
2. **`error_code` string** membuat pengecekan meleset; respons gagal dianggap sukses.
3. **Field ter-drop diam-diam** oleh proteksi mass-assignment framework — kode melaporkan sukses tapi kolom tidak berubah. Kalau nilai kembalian bilang berhasil sementara isi tabel tidak berubah, curigai ini lebih dulu.
4. **Job antre tanpa worker** — antarmuka bilang "sedang diproses" selamanya.
5. **Satu kolom status dipakai dua proses** — proses kedua menimpa status yang pertama.

Pencegahannya sama: **verifikasi dari sumber datanya**, bukan dari nilai kembalian fungsi. Setelah menyimpan, baca ulang barisnya. Setelah sinkronisasi, hitung ulang jumlahnya.

## Perbedaan versi

Versi tertera di halaman login/footer Neo Feeder (mis. `NEO FEEDER v2.3.0`, `DATABASE: 3.53`); versi aplikasi dan database dilaporkan terpisah dan bisa berbeda. Secara tidak langsung: panggil aksi khas versi tertentu — ditolak sebagai aksi tak dikenal berarti versi lebih lama.

### Yang berubah di 2.3.0

- **Captcha saat login** — memengaruhi antarmuka, **bukan** Web Service (`GetToken` tetap normal). Otomatisasi berbasis scraping antarmuka akan rusak; pindahkan ke WS.
- **Komponen evaluasi kelas** — nilai dirinci per komponen berbobot, total 100, bisa disalin dari master MK, mengacu `GetJenisEvaluasi`, dan membantu perhitungan SKS dosen. Enam aksi WS baru (lihat `api.md`).
- **Klaim MBKM Flagship** — MSIB, Kampus Mengajar, PMM, IISMA, Wirausaha Merdeka, Praktisi Mengajar didata di portal MBKM lalu diklaim di Feeder setelah sinkronisasi. **Klaim final**, tidak bisa dibatalkan lalu diklaim ulang.
- **Mahasiswa inbound** — didata sebagai ajuan di PDDikti Admin (bukan WS), disetujui kedua PT, lalu riwayat pendidikannya terbentuk otomatis dan masuk lewat sinkronisasi. Implikasi: mahasiswa bisa **muncul dari hasil tarik data** tanpa pernah dibuat di SIAKAD — alur integrasi perlu mengakomodasi ini.
- Perbaikan lain: bug klaim mahasiswa lampau, validasi kini dijalankan sebelum OTP, perbaikan input mahasiswa asing berpaspor, dan **ada perubahan struktur basis data** — periksa ulang asumsi field setelah upgrade.

### Menangani perbedaan versi dalam kode

Dari yang paling sederhana: (1) jadikan konfigurasi fitur mana yang aktif; (2) deteksi sekali saat pemasangan lalu simpan; (3) tangani penolakan dengan anggun — sebutkan kebutuhan versi minimal, jangan tampilkan error mentah.

Yang perlu dihindari: mengasumsikan semua instalasi sudah 2.3.0. Banyak PT tertinggal beberapa versi dan jadwal upgrade di luar kendali pengembang SIAKAD.

Bila menemui perilaku di luar catatan ini, periksa dokumentasi WS bawaan instalasi (`http://<host>:3003/ws/postman`) atau `GetDictionary`. **Instalasi yang dihadapi adalah kebenarannya.**
