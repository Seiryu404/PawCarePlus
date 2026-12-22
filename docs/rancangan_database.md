# Rancangan Database PawCare+

| Tabel | Fungsi |
|---|---|
| owners | Identitas pemilik, telepon, email |
| pets | Data hewan, ras, ukuran, usia, berat, catatan perawatan |
| doctors | Nama dokter dan spesialisasi |
| services | Katalog layanan, harga, durasi |
| appointments | Jadwal dokter, hewan, layanan, prioritas, status |
| queue | Antrean pemeriksaan yang terhubung ke appointment |
| medical_records | Keluhan, diagnosis, tindakan, obat, catatan |
| vaccinations | Jadwal vaksin dan status pengingat |
| kennels | Kandang, jenis/ukuran yang sesuai, kapasitas |
| boarding | Reservasi, periode, kandang, biaya, check-in/out |
| medicine | Katalog obat/perlengkapan, kategori, satuan, stok minimum, harga |
| medicine_batches | Stok setiap batch dan tanggal kedaluwarsa |
| usage_log | Riwayat pemakaian obat untuk FEFO dan prediksi |
| restock_decisions | Rekomendasi, jumlah yang disetujui, keputusan admin |
| transactions | Tagihan, diskon, total, metode, status pembayaran |
| transaction_items | Rincian layanan dan obat pada setiap transaksi |

Relasi utama: `owners 1—N pets`; `pets 1—N appointments/medical_records/vaccinations/boarding/transactions`; `doctors 1—N appointments`; `services 1—N appointments`; `medicine 1—N medicine_batches/usage_log/restock_decisions`; `transactions 1—N transaction_items`.

Database versi lama dimigrasikan dengan menambahkan kolom baru yang belum tersedia. Data tabel lama dipertahankan; tetap disarankan membuat salinan cadangan `pawcare.db` sebelum peningkatan versi.

## Tabel tambahan akun pengguna

| Tabel | Fungsi | Hubungan |
|---|---|---|
| users | Menyimpan username, password hash, salt, dan role | `owner_id` customer mengacu ke `owners.id`; role `owner` untuk pemilik klinik |

Akun pemilik klinik demo dibuat otomatis pada inisialisasi database. Customer membuat akun melalui halaman registrasi aplikasi.
