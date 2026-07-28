# Pola Integrasi & Skema SIAKAD

Rujukan saat menulis atau menilai kode integrasi secara mendalam. Prinsip ringkas (status per baris, idempotensi, antrian, validasi prasyarat, propagasi hapus) ada di SKILL.md — di sini rinciannya beserta skema dan antipattern.

## Arsitektur minimal

```
Klien WS      — satu-satunya yang tahu HTTP, token, envelope
   ↑
Service sync  — memetakan entitas lokal ↔ payload Feeder, aturan bisnis
   ↑
Pemicu        — aksi pengguna, job terjadwal, event model
```

Pemisahan ini bukan kerapian semata: bentuk envelope dan perilaku token muncul di **setiap** panggilan. Kalau tersebar, perbaikan seperti normalisasi `error_code` atau penambahan paginasi harus dikerjakan di puluhan tempat.

Tanggung jawab klien WS: kelola token (cache + perbarui), normalisasi `error_code` ke integer, ulang sekali saat 105, sediakan pengambilan berhalaman sebagai **jalur default** semua pembacaan daftar, gagalkan seluruh pengambilan bila satu halaman gagal, timeout yang bisa dikonfigurasi.

Verifikasi TLS sebaiknya bisa dimatikan lewat konfigurasi (banyak Feeder di jaringan lokal bersertifikat self-signed) tetapi **jangan dimatikan permanen di kode** — jadikan pilihan sadar per lingkungan.

## Skema: kolom yang perlu ditambahkan

**Setiap tabel yang disinkronkan** (mahasiswa, MK, kurikulum, kelas, …):

| Kolom | Guna |
|---|---|
| `id_feeder` | ID milik Feeder; nullable, kosong = belum tersinkron |
| `feeder_sync_status` | `pending` / `synced` / `failed` |
| `feeder_sync_error` | Pesan kegagalan terakhir, agar bisa ditindaklanjuti operator |

**Khusus mahasiswa** — dua kolom ID karena ada dua identitas: `id_mahasiswa` (biodata) dan `id_registrasi_mahasiswa` (pendaftaran).

**Khusus baris KRS** yang disinkronkan lewat dua jalur (peserta kelas, lalu nilai) — **dua pasang** kolom status terpisah. Satu kolom untuk dua proses akan saling menimpa dan menyembunyikan kegagalan salah satunya.

**Tabel baru** yang biasanya belum ada di SIAKAD konvensional:
- AKM per mahasiswa per semester (status, ips, ipk, sks_semester, sks_total)
- Komponen evaluasi per kelas (bila memakai 2.3.0+)
- Log sinkronisasi untuk audit — data PDDikti wajib lapor dan akan diaudit; berkas log saja tidak cukup

## Idempotensi

Rancang seolah setiap operasi berjalan dua kali: operator menekan tombol dua kali, job di-retry, jaringan putus setelah Feeder menyimpan.

Pola dasar: ID lokal kosong → `Insert` (simpan ID dari respons **segera**, sebelum pekerjaan lain); sudah ada → `Update`.

Duplikat bukan kegagalan. Feeder menolak data yang sudah ada — matkul-kurikulum yang sama, atau biodata dengan NIK yang sudah terdaftar dari PT lain. Cari ID yang ada lewat `Get*`, simpan, lanjutkan. Memperlakukannya sebagai error fatal memaksa perbaikan manual yang sebenarnya bisa otomatis.

## Antrian

Panggilan Feeder lambat dan bisa timeout — jalankan lewat antrian, jangan di dalam request HTTP.

- Sinkronisasi massal → job terpisah.
- Pekerjaan yang dipicu aksi pengguna dan tidak boleh menggagalkan aksi itu (mis. sinkron nilai setelah dosen submit) → **fail-soft**: catat kegagalan di baris terkait, jangan lempar error yang membatalkan aksi pengguna.
- Sediakan cara melihat dan mengulang job gagal.

Dokumentasikan bahwa **worker antrian wajib berjalan** — ini penyebab nomor satu laporan "sinkron tidak jalan padahal tidak ada error".

## Rekonsiliasi

Sinkronisasi satu arah lama-lama menyimpang:

- `GetDataTerhapus` — temukan yang dihapus di sisi Feeder agar SIAKAD tidak menyimpan referensi mati.
- Tarik `Get*` per entitas, bandingkan jumlah/isi dengan lokal.
- **Laporkan selisihnya, jangan otomatis menimpa** — arah kebenarannya tidak selalu jelas.

## Konfigurasi

Jadikan konfigurasi, bukan konstanta: URL WS (beda sandbox/produksi termasuk port & nama file), kredensial, opsi verifikasi TLS, timeout.

Jangan menaruh kredensial di berkas yang ikut ter-commit. Sediakan berkas contoh konfigurasi — variabel yang tidak terdokumentasi adalah penyebab umum kegagalan pemasangan. Sediakan juga perintah **cek koneksi** (token + profil PT) agar masalah kredensial/jaringan ketahuan sebelum menyalahkan logika sinkronisasi.

## Pengujian

Jangan pernah memanggil Feeder sungguhan dari pengujian otomatis — lambat, rapuh, dan berisiko menulis data uji ke pelaporan resmi.

- Tiruan tingkat HTTP (palsukan respons berdasarkan `act`) — untuk menguji klien WS termasuk paginasi dan refresh token.
- Tiruan tingkat service (ganti klien dengan objek palsu) — untuk logika pemetaan dan aturan bisnis.

Yang layak diuji: pemetaan field, idempotensi (jalankan dua kali), penanganan kegagalan (status & pesan tersimpan), paginasi (halaman penuh lalu halaman pendek), refresh token.

## Antipattern

| Antipattern | Akibat |
|---|---|
| ID Feeder jadi primary key lokal | Data lokal tak bisa dibuat sebelum sinkron berhasil |
| Menyusun/menebak ID Feeder sendiri | Ditolak Feeder |
| Sinkronisasi di dalam request HTTP | Timeout, proses setengah jalan |
| Satu kolom status untuk beberapa proses | Kegagalan tersembunyi |
| Menelan error tanpa menyimpannya | "Katanya sukses" padahal tidak; tak bisa ditindaklanjuti |
| `Get*` tanpa paginasi | Data terpotong diam-diam — paling sulit dideteksi |
| Perbandingan ketat `error_code` tanpa normalisasi | Refresh token tak jalan pada sebagian instalasi |
| Verifikasi TLS dimatikan permanen di kode | Risiko keamanan saat pindah ke jaringan publik |
| Hanya menyimpan salah satu ID mahasiswa | Transaksi akademik atau deteksi duplikat mustahil |
| Hardcode kode referensi (status, agama, dsb.) | Salah lapor tanpa terdeteksi; kode beda antar versi |
