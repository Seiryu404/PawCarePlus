# PawCare+ — Status Implementasi

## Teknologi
- Python 3.10+
- CustomTkinter untuk desktop GUI modern
- SQLite untuk penyimpanan lokal
- OOP dan modular programming

## Matriks fitur

| Fitur | Implementasi pada versi ini |
|---|---|
| Pet & Owner Management | Data pemilik, kontak, beberapa hewan per pemilik, ras, usia, berat, catatan, dan edit data hewan. |
| Appointment & Priority Queue | Data dokter/spesialisasi dan jam praktik, katalog layanan, validasi jam praktik serta bentrok jadwal dokter, prioritas antrean, status appointment. |
| Veterinary Service Management | Katalog layanan, harga, durasi, dan penggunaan harga pada tagihan. |
| Medical Record & Vaccination Reminder | Keluhan, diagnosis, tindakan, catatan obat, pengingat vaksin 30 hari, serta pemakaian obat dari batch FEFO saat dipilih di form rekam medis. |
| Pet Hotel & Kennel Allocation | Reservasi, pencocokan jenis/ukuran, kapasitas dan rentang tanggal, status check-in/check-out. |
| Medicine & Inventory | Kategori, satuan, harga, stok minimum, batch, kedaluwarsa, alert stok, dan FEFO. |
| Predictive Inventory & Restock | Rata-rata pemakaian 30 hari untuk proyeksi 14 hari; admin dapat mengubah jumlah dan menyetujui/menolak rekomendasi. |
| Payment & Transaction | Tagihan layanan dan obat, kuantitas, diskon, metode, status pembayaran. |
| Dashboard & Report | Ringkasan operasional, alert vaksin/stok/kedaluwarsa, pendapatan, layanan teratas, transaksi. |

## Alur kerja yang disarankan
1. Tambahkan dokter dan data pemilik/hewan.
2. Atur appointment memakai katalog layanan.
3. Catat hasil pemeriksaan; saat obat inventaris dipilih, stok dikurangi dengan FEFO.
4. Buat jadwal vaksin berikutnya bila diperlukan.
5. Reservasi pet hotel dan perbarui status check-in/check-out.
6. Buat transaksi layanan dan obat, lalu catat status pembayaran.
7. Jalankan analisis restock dan tinjau rekomendasi pengadaan.

## Algoritma dan batasan
- Priority Queue: urut prioritas Darurat, Tinggi, Normal, Rendah; FIFO untuk prioritas yang sama.
- Schedule Conflict: pemeriksaan interval waktu dokter berdasarkan durasi appointment.
- Kennel Allocation: kecocokan jenis dan ukuran, kapasitas kandang, dan rentang tanggal reservasi.
- FEFO: batch dengan kedaluwarsa terdekat digunakan lebih dahulu; batch kedaluwarsa tidak digunakan.
- Predictive Restock: total pemakaian pada 30 hari terakhir dibagi 30, dikalikan horizon 14 hari, lalu dikurangi stok saat ini. Ini peramalan rata-rata sederhana, bukan AI/ML.

## Konsep OOP
- Encapsulation: atribut model `Hewan` dan satu lapisan service untuk mengelola perubahan data.
- Inheritance: `Kucing`, `Anjing`, `Kelinci` menurunkan class `Hewan`.
- Abstraction: `Layanan` adalah abstract base class.
- Polymorphism: jenis layanan memiliki implementasi `hitung_biaya()`.
- Modular design: GUI, service, algoritma, model, dan database berada pada modul berbeda.

## Pengembangan lanjutan yang disarankan
- Login dan hak akses Admin/Dokter/Kasir.
- Ekspor laporan PDF/CSV dan cetak invoice.
- Kalender visual dokter dan konfigurasi jam praktik.
- Pengelolaan master kandang/kapasitas melalui GUI.
- Audit log, backup terjadwal, dan pengujian keamanan sebelum penggunaan nyata.


## Perubahan katalog layanan
- Admin dapat menambah dan mengedit nama, kategori, harga, dan durasi layanan.
- Layanan dapat dinonaktifkan tanpa menghapus relasi appointment historis.
- Harga katalog terbaru digunakan untuk transaksi baru; detail transaksi lama tetap menyimpan snapshot harga sebelumnya.

## Login dan pembagian peran
- Login menggunakan akun dengan peran `owner` (pemilik klinik) atau `customer`.
- Pemilik klinik mendapat dashboard operasional dan menu pengelolaan penuh.
- Customer dapat mendaftar melalui form registrasi dan mendapat portal terbatas untuk data hewan, appointment, rekam medis/vaksin, penitipan, serta tagihan miliknya.
- Password disimpan dalam bentuk hash PBKDF2-HMAC-SHA256 bersalt.
- Query untuk data customer difilter berdasarkan `owner_id`; service juga memvalidasi kepemilikan hewan saat customer membuat appointment atau reservasi.
