---
name: neo-feeder
description: Pengetahuan lengkap PDDikti Neo Feeder — Web Service API (act/token/record/key, GetToken, error_code), alur pelaporan awal & akhir semester, model data dan relasi ID (id_mahasiswa vs id_registrasi_mahasiswa, id_semester YYYYT), serta pola integrasi SIAKAD (sinkronisasi, idempotensi, status sync, antrian, penanganan gagal). Gunakan skill ini setiap kali muncul istilah Neo Feeder, PDDikti, Feeder, Dikti, pelaporan akademik, sinkronisasi SIAKAD, KRS/kelas kuliah/peserta kelas, AKM, nilai perkuliahan, komponen evaluasi, mahasiswa lulus/DO, MBKM, atau saat pengguna membangun/memperbaiki/mendebug integrasi sistem akademik dengan Feeder — termasuk ketika mereka hanya menyebut "sinkron ke dikti", "lapor PDDikti", "id_registrasi_mahasiswa", "kelas kuliah tidak masuk", atau menempelkan error_code Feeder tanpa menyebut nama Neo Feeder.
---

# Neo Feeder (PDDikti)

Neo Feeder adalah aplikasi pelaporan pendidikan tinggi milik Ditjen Diktiristek. SIAKAD kampus berkomunikasi dengannya lewat **Web Service** berbasis HTTP POST.

**Halaman ini memuat ±80% yang dibutuhkan.** Referensi di bawah hanya dibuka bila jawabannya benar-benar tidak ada di sini — lihat [Kapan membuka referensi](#kapan-membuka-referensi).

## Tiga model mental

**1. Feeder adalah database berjenjang, bukan API bebas.** Hampir semua entitas mensyaratkan induknya sudah ada dan ber-ID Feeder. Menyimpan kelas sebelum mata kuliah tersinkron akan gagal karena `id_matkul` belum ada. Urutan sinkronisasi karena itu **syarat, bukan preferensi**.

**2. Feeder pemilik ID, SIAKAD pemilik isi.** SIAKAD menyimpan datanya sendiri lalu mencatat ID milik Feeder sebagai referensi. Jangan jadikan ID Feeder sebagai primary key lokal, dan jangan pernah menyusun/menebak ID sendiri — selalu ambil dari respons `Insert*` atau `Get*`.

**3. Periode pelaporan bisa terkunci.** PT hanya boleh menulis untuk semester yang periodenya dibuka Diktiristek. Operasi yang datanya benar tetap ditolak bila periodenya tutup — periksa ini sebelum mencurigai kode.

## Protokol Web Service

Semua permintaan **POST** ke satu endpoint; aksi ditentukan field `act`.

```
POST http://<host-feeder>:3003/ws/live2.php     # sandbox2.php untuk uji coba
Content-Type: application/json
```

Port/nama file berbeda antar instalasi — jadikan konfigurasi, jangan hardcode.

```jsonc
{ "act": "GetToken", "username": "...", "password": "..." }
// → {"error_code":0,"data":{"token":"..."}}   token dicache, diperbarui saat kedaluwarsa

{ "act": "GetListMahasiswa", "token": "...", "filter": "", "order": "", "limit": 500, "offset": 0 }
{ "act": "InsertMataKuliah",  "token": "...", "record": { /* kolom */ } }
{ "act": "UpdateMataKuliah",  "token": "...", "key": { "id_matkul": "..." }, "record": { /* kolom */ } }
{ "act": "DeleteMataKuliah",  "token": "...", "key": { "id_matkul": "..." } }
```

Respons selalu `{ "error_code": 0, "error_desc": "", "data": ... }`. Hanya `0` yang berarti sukses; selain itu `data` tidak bisa dipercaya. `Insert*` sukses mengembalikan ID baru di `data` — **simpan segera**, itu satu-satunya cara mendapatkannya tanpa query ulang.

`filter` adalah potongan SQL WHERE, bukan objek: `"id_prodi = 'uuid' and id_semester = '20241'"`. Nilai string wajib berkutip tunggal.

### Empat jebakan yang rutin memakan korban

1. **`error_code` bisa berupa string** (`"0"`, `"105"`). Perbandingan ketat (`=== 0`) meleset dan logika refresh token tak pernah jalan. Normalisasi ke integer sekali, tepat setelah decode JSON.
2. **Token kedaluwarsa = `error_code` 105.** Ambil token baru lalu ulangi permintaan **sekali** (batasi agar tidak berulang saat kredensial memang salah).
3. **`Get*` selalu dibatasi `limit`.** Tanpa paginasi data terpotong **diam-diam** — tanpa error, hanya baris hilang. Paling berbahaya pada wilayah (puluhan ribu baris) dan daftar mahasiswa. Ulangi dengan menaikkan `offset` sampai satu halaman < `limit`.
4. **Kegagalan satu halaman = gagalkan seluruh pengambilan.** Mengembalikan data sebagian lebih berbahaya daripada mengembalikan kegagalan, karena pemanggil menyimpannya dan mengira lengkap.

## Rantai ketergantungan

Kerjakan dari atas; tiap langkah butuh ID dari langkah di atasnya.

```
Referensi (wilayah, agama, jenis evaluasi, status mahasiswa, …) → sekali di awal, diperbarui berkala
  └─ Profil PT
       └─ Program Studi
            ├─ Semester/Periode ── Mata Kuliah ── Kurikulum ── Matkul Kurikulum
            ├─ Dosen + penugasan (umumnya tarik saja)
            └─ Mahasiswa: Biodata → Riwayat Pendidikan  ⇒ id_registrasi_mahasiswa

  AWAL SEMESTER   Kelas Kuliah → Dosen Pengajar → Peserta Kelas (KRS) → AKM awal
  AKHIR SEMESTER  [Komponen Evaluasi → Nilai Komponen] → Nilai Akhir
                  → AKM diperbarui (IPS/IPK/SKS) → Aktivitas & Prestasi → Lulus/DO
```

Referensi kosong menyebabkan kegagalan di tahap akhir dengan pesan yang tidak menyebut referensi sama sekali.

## Semantik ID

Kesalahan termahal dalam integrasi Feeder adalah tertukarnya dua ID mahasiswa:

| ID | Dibuat oleh | Arti | Dipakai untuk |
|---|---|---|---|
| `id_mahasiswa` | `InsertBiodataMahasiswa` | **Orang**, seumur hidup lintas PT | Membuat riwayat pendidikan, deteksi duplikat |
| `id_registrasi_mahasiswa` | `InsertRiwayatPendidikanMahasiswa` | **Pendaftaran** orang itu di satu prodi | Peserta kelas, nilai, AKM, aktivitas, lulus/DO |

Hampir semua transaksi akademik memakai `id_registrasi_mahasiswa`. **Simpan keduanya** — hanya salah satu membuat transaksi atau deteksi duplikat mustahil.

Sama halnya pada dosen: mengajar/membimbing/menguji memakai **`id_registrasi_dosen`** (penugasan di PT), bukan `id_dosen`.

**`id_semester`** = `YYYYT`: tahun ajaran mulai + `1` ganjil / `2` genap / `3` pendek. `20241` = Ganjil 2024/2025, `20242` = Genap 2024/2025 — keduanya di tahun ajaran yang sama. Satu tahun ajaran berisi 2–3 semester; memetakan keduanya satu-ke-satu adalah kesalahan desain yang mahal diperbaiki belakangan. Semester pendek sering ditolak sebagai periode masuk mahasiswa.

## Aksi yang paling sering dipakai

Cukup untuk sebagian besar pekerjaan; katalog lengkap (±90 aksi) ada di `references/api.md`.

| Domain | Aksi |
|---|---|
| Umum | `GetToken`, `GetProfilPT`, `GetPeriode`, `GetDictionary`, `GetDataTerhapus` |
| Prodi/semester | `GetProdi`, `GetSemester`, `GetListSkalaNilaiProdi` |
| Mahasiswa | `GetListMahasiswa`, `InsertBiodataMahasiswa`, `UpdateBiodataMahasiswa`, `InsertRiwayatPendidikanMahasiswa`, `GetListRiwayatPendidikanMahasiswa` |
| Mata kuliah/kurikulum | `GetListMataKuliah`, `InsertMataKuliah`, `InsertKurikulum`, `InsertMatkulKurikulum` |
| Kelas | `GetListKelasKuliah`, `InsertKelasKuliah`, `UpdateKelasKuliah`, `DeleteKelasKuliah` |
| Dosen | `GetListDosen`, `GetListPenugasanDosen`, `InsertDosenPengajarKelasKuliah` |
| KRS & nilai | `InsertPesertaKelasKuliah`, `DeletePesertaKelasKuliah`, `UpdateNilaiPerkuliahanKelas`, `GetDetailNilaiPerkuliahanKelas` |
| AKM | `InsertPerkuliahanMahasiswa`, `UpdatePerkuliahanMahasiswa` |
| Aktivitas | `InsertAktivitasMahasiswa`, `InsertAnggotaAktivitasMahasiswa`, `InsertBimbingMahasiswa`, `InsertUjiMahasiswa` |
| Kelulusan | `InsertMahasiswaLulusDO` |
| Komponen evaluasi (2.3.0+) | `InsertKomponenEvaluasiKelas`, `UpdateNilaiPerkuliahanKelasKomponenEvaluasi`, `SalinKomponenEvaluasiMatkul` |
| MBKM Flagship (2.3.0+) | `GetListAktivitasMahasiswaMBKMFlagship`, `InsertAktivitasMahasiswaMBKMFlagship` |

**Jangan mengarang nama aksi.** Feeder menolak aksi tak dikenal, penamaannya tidak konsisten (`GetList…`, `GetDetail…`, `Salin…`), dan nama karangan terdengar meyakinkan sampai kodenya gagal di produksi. Bila ragu, verifikasi dengan `GetDictionary` atau dokumentasi WS bawaan instalasi (`http://<host>:3003/ws/postman`).

## Prinsip integrasi SIAKAD

**Status sinkronisasi per baris**, bukan global: kolom ID Feeder, status (`pending`/`synced`/`failed`), pesan error terakhir. Saat 12 dari 3.000 mahasiswa gagal, inilah satu-satunya cara menemukannya. Bila satu baris disinkronkan lewat dua proses berbeda (mis. peserta kelas lalu nilai), pakai **kolom status terpisah** — satu kolom akan saling menimpa dan menyembunyikan kegagalan.

**Idempoten.** Sinkronisasi pasti diulang. Pola: ID lokal kosong → `Insert`, sudah ada → `Update`. Perlakukan error duplikat sebagai kondisi **pulih** (cari ID lewat `Get*`, simpan, lanjut), bukan kegagalan fatal — ini sering terjadi pada mahasiswa yang sudah terdaftar dari PT lain.

**Lewat antrian, bukan di dalam request HTTP.** Panggilan Feeder lambat dan bisa timeout. Konsekuensinya **worker antrian wajib berjalan** — ini penyebab nomor satu keluhan "sinkron tidak jalan padahal tidak ada error".

**Validasi prasyarat sebelum memanggil Feeder.** "Program studi belum disinkronkan" jauh lebih berguna bagi operator daripada meneruskan pesan Feeder yang samar, sekaligus menghemat panggilan yang pasti gagal.

**Propagasikan penghapusan**: hapus di Feeder dulu, baru lokal; kalau gagal, batalkan agar tidak ada baris yatim. Urutannya anak dulu baru induk (riwayat sebelum biodata, peserta sebelum kelas).

**Jangan panggil Feeder sungguhan dari pengujian otomatis** — lambat, rapuh, dan berisiko menulis data uji ke pelaporan resmi. Palsukan di tingkat HTTP (berdasarkan `act`) atau ganti kliennya.

## Kapan membuka referensi

Halaman ini sudah cukup untuk pertanyaan umum. **Buka file di bawah hanya bila spesifik dibutuhkan** — membaca semuanya memboroskan konteks tanpa menambah akurasi.

| File | Buka hanya jika |
|---|---|
| `references/api.md` | Butuh aksi di luar tabel di atas, atau bentuk `record`/`key` dan daftar field wajib per entitas |
| `references/alur-semester.md` | Menyusun/mengurutkan pelaporan satu semester penuh, atau butuh checklist & aturan periode |
| `references/integrasi.md` | Menulis atau menilai kode integrasi secara mendalam: skema kolom, rekonsiliasi, antipattern |
| `references/masalah.md` | Ada yang gagal/tidak muncul, atau perlu tahu beda perilaku antar versi Feeder (mis. 2.3.0) |

Untuk memeriksa instalasi nyata (cek koneksi, lihat bentuk data sebelum menulis mapping), jalankan `scripts/feeder_probe.py` — satu panggilan `Get*` lebih akurat daripada menebak.

## Batas pengetahuan

Neo Feeder berkembang dan banyak instalasi tertinggal versi. Bila ada yang tidak cocok dengan skill ini, **instalasi yang dihadapi adalah kebenarannya** — verifikasi lewat `GetDictionary`, `scripts/feeder_probe.py`, atau dokumentasi WS bawaan, lalu sampaikan ketidakcocokannya kepada pengguna alih-alih memaksakan asumsi di sini.
