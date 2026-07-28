# Alur Pelaporan per Semester

Rujukan saat menyusun/mengurutkan pelaporan satu semester penuh. Rantai ketergantungan ringkas ada di SKILL.md; di sini rinciannya per tahap.

## Prasyarat sekali jalan

1. **Referensi Dikti** — sering diremehkan padahal komponen evaluasi butuh `GetJenisEvaluasi`, AKM butuh `GetStatusMahasiswa`, riwayat pendidikan butuh jenis/jalur daftar dan pembiayaan. Referensi kosong menyebabkan kegagalan di tahap jauh berikutnya, dengan pesan yang tidak menyebut referensi sama sekali.
2. **Profil PT** — verifikasi kredensial & identitas.
3. **Program studi** — `id_prodi` adalah sandaran hampir semua entitas.
4. **Semester** — tandai yang aktif (`a_periode_aktif = 1`).
5. **Dosen & penugasan** — tarik beserta `id_registrasi_dosen`.
6. **Mata kuliah → kurikulum → matkul kurikulum**.

## Fase 1 — awal semester

### Mahasiswa baru
Dua langkah berurutan (biodata → riwayat), simpan **kedua** ID. Kegagalan yang sering terjadi: NISN tidak valid, wilayah kurang detail, `biaya_masuk` 0, periode masuk semester pendek, atau orang tersebut sudah punya biodata dari PT lain (cari `id_mahasiswa` lewat NIK, jangan buat baru).

### Kelas kuliah
Butuh `id_prodi`, `id_semester`, `id_matkul` yang sudah ber-ID Feeder. Bisa juga ditarik (`GetListKelasKuliah`) bila kelas dibuat langsung di Feeder — berguna saat migrasi.

### Dosen pengajar
Tiap kelas perlu pengajar ber-`id_registrasi_dosen`. Dosen tanpa penugasan Feeder membuat langkah ini gagal — dan itu bukan kesalahan data kelas.

### Peserta kelas (KRS)
Kirim hanya KRS yang **sudah disetujui**, bukan draf, agar Feeder tidak dipenuhi data yang masih berubah.

### AKM awal
Status mahasiswa + SKS diambil; IPS/IPK menyusul setelah nilai keluar. Mahasiswa tanpa AKM dianggap tidak aktif — berdampak langsung pada pelaporan dan akreditasi.

### Checkpoint awal semester
- [ ] Semua mahasiswa aktif punya AKM semester berjalan
- [ ] Semua kelas yang ditawarkan punya `id_kelas_kuliah`
- [ ] Semua kelas punya minimal satu dosen pengajar
- [ ] Peserta kelas sesuai KRS yang disetujui

## Fase 2 — akhir semester

1. **Skala nilai** — pastikan cocok dengan yang dipakai SIAKAD. Lebih baik ketahuan sekarang daripada saat 2.000 baris nilai ditolak.
2. **Komponen evaluasi** (2.3.0+, opsional tapi dianjurkan) — total bobot 100; bisa disalin dari master MK. Juga membantu Feeder menghitung SKS dosen.
3. **Nilai akhir** — `UpdateNilaiPerkuliahanKelas` per peserta; verifikasi dengan `GetDetailNilaiPerkuliahanKelas` bila ragu.
4. **Perbarui AKM** — IPS semester ini, IPK kumulatif, SKS semester & total. IPS = rata-rata bobot nilai terhadap SKS semester berjalan; IPK atas seluruh riwayat bernilai. Konsistensinya diperiksa saat evaluasi PDDikti.
5. **Aktivitas & prestasi** — skripsi/PKL/KKN/MBKM: aktivitas + anggota + pembimbing + penguji.
6. **Lulus/DO** — langkah paling akhir.

### Checkpoint akhir semester
- [ ] Seluruh peserta kelas punya nilai
- [ ] AKM diperbarui dengan IPS/IPK final
- [ ] Lulusan tercatat dan tidak lagi muncul aktif di semester berikutnya

## Periode pelaporan

Diktiristek membuka/menutup periode per semester; selama tertutup, penulisan ditolak.

- Cek `GetPeriode` sebelum operasi tulis massal. Cache sebentar (mis. 30 menit), jangan lama — statusnya berubah.
- **Beberapa periode bisa terbuka bersamaan.** Contoh nyata: di awal Genap, periode Ganjil masih dibuka untuk menuntaskan nilai. Jangan asumsikan hanya ada satu semester "aktif" untuk menulis.
- Bedakan tiga peran semester yang sering dicampur jadi satu penanda: semester **pengisian KRS**, semester **pembelajaran berjalan**, dan semester **pelaporan yang masih terbuka**. Sistem dengan satu penanda "semester aktif" akan kesulitan pada masa transisi.

## Koreksi data yang sudah dilaporkan

Data pada periode tertutup tidak bisa diubah sembarangan; jalur resminya mengajukan **pembukaan periode transaksi** ke Diktiristek/LLDikti. Karena itu validasi di sisi SIAKAD sebelum mengirim jauh lebih murah daripada mengoreksi setelahnya.
