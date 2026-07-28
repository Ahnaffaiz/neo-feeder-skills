# Katalog Aksi & Field Neo Feeder

Rujukan lengkap saat aksi yang dibutuhkan tidak ada di tabel SKILL.md, atau saat butuh bentuk `record`/`key` dan daftar field.

Bentuk payload umum, aturan `filter`, dan empat jebakan protokol ada di SKILL.md — tidak diulang di sini.

## Daftar isi
[Umum](#umum) · [PT & Prodi](#pt--prodi) · [Referensi](#referensi) · [Mahasiswa](#mahasiswa) · [Mata kuliah & kurikulum](#mata-kuliah--kurikulum) · [Kelas](#kelas) · [Dosen](#dosen) · [KRS & nilai](#krs--nilai) · [Komponen evaluasi](#komponen-evaluasi-230) · [AKM](#akm) · [Aktivitas](#aktivitas-bimbingan-penguji) · [MBKM](#mbkm-flagship-230) · [Lulus/DO](#lulusdo) · [Transkrip](#transkrip--ekspor)

## Umum

| act | Guna |
|---|---|
| `GetToken` | Ambil token (`username` + `password`, tanpa token) |
| `GetDictionary` | Struktur tabel/field yang dikenali instalasi — untuk verifikasi nama field |
| `GetPeriode` | Periode pelaporan per prodi + status buka/tutup |
| `GetPeriodeLampau` | Periode sebelumnya |
| `GetDataTerhapus` | Data yang dihapus di sisi Feeder (untuk rekonsiliasi) |

## PT & Prodi

`GetProfilPT` (profil PT sendiri — cara tercepat memastikan kredensial), `GetAllPT` + `GetCountPerguruanTinggi` (PT nasional, untuk PT asal mahasiswa pindahan), `GetAllProdi` (prodi nasional), `GetProdi` (prodi milik PT ini — sumber `id_prodi`), `GetCountProdi`.

## Referensi

Baca-saja; sinkronkan di awal lalu perbarui berkala.

`GetAgama` · `GetWilayah` (**dataset besar, wajib paginasi**) · `GetLevelWilayah` · `GetNegara` · `GetJenjangPendidikan` · `GetPekerjaan` · `GetPenghasilan` · `GetAlatTransportasi` · `GetJenisTinggal` · `GetKebutuhanKhusus` (nilainya sering **kombinasi**, bukan pilihan tunggal) · `GetStatusMahasiswa` (dipakai AKM) · `GetJenisKeluar` · `GetJenisPendaftaran` · `GetJalurMasuk` · `GetPembiayaan` · `GetJenisPrestasi` · `GetTingkatPrestasi` · `GetJenisAktivitasMahasiswa` · `GetKategoriKegiatan` · `GetJenisSubstansi` · `GetJenisSertifikasi` · `GetJenisEvaluasi` (**wajib** untuk komponen evaluasi 2.3.0) · `GetLembagaPengangkat` · `GetStatusKeaktifanPegawai` · `GetStatusKepegawaian` · `GetIkatanKerjaSdm` · `GetJabfung` · `GetPangkatGolongan` · `GetBentukPendidikan` · `GetJenisSMS` · `GetListBidangMinat`

`GetSemester` — field penting: `id_semester`, `nama_semester`, `tanggal_mulai`, `tanggal_selesai`, `a_periode_aktif` (`1` = semester aktif).

`GetListSkalaNilaiProdi` / `GetCountSkalaNilaiProdi` — skala nilai per prodi (huruf, bobot, rentang). Harus cocok dengan skala lokal atau nilai ditolak.

Jangan hardcode kode referensi (mis. status mahasiswa) — kode bisa berbeda antar versi. Ambil dari tabel referensi dan cocokkan berdasarkan nama.

## Mahasiswa

`GetListMahasiswa`, `GetBiodataMahasiswa`, `InsertBiodataMahasiswa` → `id_mahasiswa`, `UpdateBiodataMahasiswa`, `DeleteBiodataMahasiswa` (key: `id_mahasiswa`).

Field biodata umum wajib: `nama_mahasiswa`, `jenis_kelamin` (`L`/`P`), `tempat_lahir`, `tanggal_lahir`, `id_agama`, `nik`, `nisn`, `id_wilayah`, `nama_ibu_kandung`. NISN divalidasi ketat (umumnya 10 digit). Mahasiswa asing memakai paspor menggantikan NIK dan mengisi `id_negara`.

`GetListRiwayatPendidikanMahasiswa`, `InsertRiwayatPendidikanMahasiswa` → **`id_registrasi_mahasiswa`**, `UpdateRiwayatPendidikanMahasiswa`, `DeleteRiwayatPendidikanMahasiswa` (key: `id_registrasi_mahasiswa`).

Field riwayat: `id_mahasiswa`, `id_prodi`, `id_jenis_daftar`, `id_jalur_daftar`, `id_periode_masuk` (= `id_semester`), `tanggal_daftar`, `id_pembiayaan`, `biaya_masuk`; pindahan menambah `id_perguruan_tinggi_asal`, `id_prodi_asal`, `sks_diakui`.

Catatan lapangan: `biaya_masuk` sering wajib > 0; `id_periode_masuk` berakhiran `3` (semester pendek) umumnya ditolak. Urutan buat: biodata → riwayat. Urutan hapus terbalik.

## Mata kuliah & kurikulum

`GetListMataKuliah`, `InsertMataKuliah` → `id_matkul`, `UpdateMataKuliah`, `DeleteMataKuliah`.

Field MK: `id_prodi`, `kode_mata_kuliah`, `nama_mata_kuliah`, `sks_mata_kuliah`, `sks_tatap_muka`, `sks_praktek`, `sks_praktek_lapangan`, `sks_simulasi`, `id_jenis_mata_kuliah`, `a_sap`, `a_silabus`, `a_bahan_ajar`, `a_diktat`, `acara_praktek`. Total SKS harus konsisten dengan rinciannya.

`GetListKurikulum`, `InsertKurikulum` → `id_kurikulum`, `UpdateKurikulum`, `DeleteKurikulum`. Menyimpan total SKS lulus/wajib/pilihan dan semester berlaku.

`GetMatkulKurikulum`, `InsertMatkulKurikulum` (butuh `id_kurikulum` + `id_matkul`, menyimpan `semester` dan `apakah_wajib`), `UpdateMatkulKurikulum`, `DeleteMatkulKurikulum`.

Menyisipkan matkul-kurikulum yang sudah ada mengembalikan error duplikat — perlakukan sebagai "sudah sinkron".

Untuk perhitungan SKS KRS, SKS pada kaitan kurikulum lebih tepat dijadikan acuan daripada SKS master MK bila berbeda.

## Kelas

`GetListKelasKuliah` (filter umum `id_prodi` + `id_semester`), `GetDetailKelasKuliah`, `InsertKelasKuliah` → `id_kelas_kuliah`, `UpdateKelasKuliah`, `DeleteKelasKuliah`.

Field: `id_prodi`, `id_semester`, `id_matkul`, `nama_kelas_kuliah`, `bahasan`, `kapasitas`, `lingkup`, `mode`, `tanggal_mulai_efektif`, `tanggal_akhir_efektif`.

Kelas tidak bisa dihapus selama masih punya peserta.

## Dosen

`GetListDosen`, `DetailBiodataDosen`, `GetListPenugasanDosen` (→ `id_registrasi_dosen`), `GetListPenugasanSemuaDosen`, `InsertDosenPengajarKelasKuliah`, `GetDosenPengajarKelasKuliah`.

Biodata dosen umumnya **tidak dikelola lewat WS** — dikelola di PDDikti Admin/SISTER lalu ditarik. Jangan bangun alur "push dosen" kecuali instalasi mengizinkan.

Field pengajar: `id_kelas_kuliah`, `id_registrasi_dosen`, `id_jenis_evaluasi`, `id_substansi`, `sks_substansi_total`, `rencana_minggu_pertemuan`, `realisasi_minggu_pertemuan`.

## KRS & nilai

| act | Catatan |
|---|---|
| `InsertPesertaKelasKuliah` | `id_registrasi_mahasiswa` + `id_kelas_kuliah` — inilah wujud KRS di Feeder |
| `DeletePesertaKelasKuliah` | Untuk drop/batal setelah tersinkron |
| `UpdateNilaiPerkuliahanKelas` | key: `id_registrasi_mahasiswa` + `id_kelas_kuliah`; record: `nilai_angka`, `nilai_huruf`, `nilai_indeks` |
| `GetDetailNilaiPerkuliahanKelas` | Verifikasi nilai yang tersimpan |

Ketiga bentuk nilai harus konsisten satu sama lain **dan** dengan skala nilai prodi.

## Komponen evaluasi (2.3.0+)

Merinci nilai akhir jadi komponen berbobot; **total bobot satu kelas harus 100**.

| act | Payload |
|---|---|
| `GetListKomponenEvaluasiKelas` | `filter`, `order`, `limit`, `offset` |
| `InsertKomponenEvaluasiKelas` | record: `id_kelas_kuliah`, `id_jenis_evaluasi`, `nama`, `nama_inggris`, `nomor_urut`, `bobot_evaluasi` → `id_komponen_evaluasi` |
| `UpdateKomponenEvaluasiKelas` | key: `id_komponen_evaluasi`; record sama seperti insert |
| `SalinKomponenEvaluasiMatkul` | key: `id_kelas_kuliah` + `id_matkul` — salin rencana evaluasi dari master MK |
| `GetRiwayatNilaiMahasiswaKomponenEvaluasi` | `filter`, `order`, `limit`, `offset` |
| `UpdateNilaiPerkuliahanKelasKomponenEvaluasi` | key: `id_komponen_evaluasi` + `id_registrasi_mahasiswa`; record: `nilai_komponen_evaluasi` |

Komponen evaluasi **melengkapi**, tidak menggantikan, nilai akhir — `UpdateNilaiPerkuliahanKelas` tetap dikirim. `id_jenis_evaluasi` diambil dari `GetJenisEvaluasi`, dicocokkan berdasarkan nama.

Perhatikan satuan `bobot_evaluasi`: antarmuka menampilkan persen (0–100) sementara payload WS pada sebagian instalasi mengharapkan pecahan (0–1). Verifikasi sebelum kirim massal — salah satuan membuat total dianggap ≠ 100.

## AKM

`InsertPerkuliahanMahasiswa`, `UpdatePerkuliahanMahasiswa` (key: `id_registrasi_mahasiswa` + `id_semester`), `DeletePerkuliahanMahasiswa`.

Field: `id_registrasi_mahasiswa`, `id_semester`, `id_status_mahasiswa`, `ips`, `ipk`, `sks_semester`, `sks_total`, `biaya_kuliah_smt`.

Satu baris per mahasiswa per semester, diisi **dua kali**: awal semester (status + SKS diambil) dan akhir (IPS/IPK setelah nilai keluar). **Mahasiswa tanpa AKM dianggap tidak aktif** oleh PDDikti meski KRS dan nilainya ada.

## Aktivitas, bimbingan, penguji

`InsertAktivitasMahasiswa` → `id_aktivitas`, `UpdateAktivitasMahasiswa`, `GetListAktivitasMahasiswa`, `InsertAnggotaAktivitasMahasiswa`, `DeleteAnggotaAktivitasMahasiswa`, `InsertBimbingMahasiswa`, `DeleteBimbingMahasiswa`, `GetListBimbingMahasiswa`, `InsertUjiMahasiswa`.

Untuk skripsi/tesis, PKL, KKN, MBKM mandiri. Aktivitas individual pun tetap memerlukan baris anggota pada sebagian instalasi. Pembimbing & penguji memakai `id_registrasi_dosen`.

## MBKM Flagship (2.3.0+)

Program MBKM nasional (MSIB, Kampus Mengajar, PMM, IISMA, Wirausaha Merdeka, Praktisi Mengajar) didata di portal MBKM, lalu PT **mengklaim** — bukan input dari nol.

`GetListAktivitasMahasiswaMBKMFlagship` (`filter`/`order`/`limit`/`offset`) dan `InsertAktivitasMahasiswaMBKMFlagship` (key: `id_mbkm_flagship`).

Sinkronisasi Feeder harus dijalankan lebih dulu agar daftar klaim terisi. **Klaim bersifat final** — tidak bisa dihapus lalu diklaim ulang.

## Lulus/DO

`InsertMahasiswaLulusDO` — field: `id_registrasi_mahasiswa`, `id_jenis_keluar`, `tanggal_keluar`, `keterangan`; untuk lulus tambah `nomor_sk_yudisium`, `tanggal_sk_yudisium`, `ipk`, `no_seri_ijazah`, `jalur_skripsi`, `judul_skripsi`.

Syaratnya AKM semester terakhir benar dan nilai lengkap — ini langkah paling akhir dalam rantai.

## Transkrip & ekspor

`GetTranskripMahasiswa` (transkrip versi Feeder, untuk verifikasi silang), `ExportDataMahasiswa`.
