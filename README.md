# PawCare+ — Smart Veterinary Clinic & Pet Hotel Management System

Aplikasi desktop untuk manajemen klinik hewan dan pet hotel menggunakan **Python, CustomTkinter, SQLite, dan OOP**.

## 1. Instalasi

Gunakan Python 3.10 atau lebih baru. Dari folder `PawCarePlus`, jalankan:

```bash
python -m pip install -r requirements.txt
```

## 2. Menjalankan aplikasi

```bash
python main.py
```

Database `pawcare.db` dibuat otomatis pada folder project. Jika menjalankan aplikasi dari versi PawCare+ lama, salin file `pawcare.db` lama ke folder project baru terlebih dahulu. Sistem membuat kolom dan tabel baru melalui migrasi tanpa menghapus data tabel lama.

## 3. Fitur aplikasi

1. **Pet & Owner Management** — menyimpan data pemilik (telepon/email) dan banyak hewan per pemilik, termasuk jenis, ras, ukuran, usia, berat badan, serta catatan perawatan.
2. **Appointment & Priority Queue** — mengelola dokter, spesialisasi, jam praktik, layanan, durasi, jadwal, dan prioritas. Sistem memeriksa jam praktik dan mencegah bentrok waktu dokter dan mengurutkan antrean Darurat, Tinggi, Normal, Rendah; prioritas sama mengikuti FIFO.
3. **Veterinary Service Management** — katalog layanan dapat ditambah, diedit, dan dinonaktifkan. Admin bisa mengubah nama, kategori, harga, serta durasi layanan langsung dari tombol Edit. Harga terbaru digunakan untuk transaksi baru; transaksi lama tetap menyimpan harga saat transaksi dibuat.
4. **Medical Record & Vaccination Reminder** — mencatat keluhan, diagnosis dokter, tindakan, obat, serta jadwal vaksinasi. Pemberitahuan vaksin menampilkan jadwal dalam 30 hari.
5. **Pet Hotel & Intelligent Kennel Allocation** — rekomendasi kandang berdasar jenis/ukuran dan cek bentrok periode; status reservasi dapat diubah ke Check-in dan Check-out.
6. **Medicine & Inventory Management** — obat, kategori, satuan, stok minimum, batch, kedaluwarsa, peringatan stok menipis, serta pengeluaran stok FEFO.
7. **Predictive Inventory & Restock Recommendation** — rata-rata pemakaian historis 30 hari dipakai untuk mengestimasi kebutuhan 14 hari. Admin dapat meninjau, mengubah jumlah, menyetujui, atau menolak rekomendasi.
8. **Payment & Transaction Management** — membuat transaksi dari katalog layanan, menghitung kuantitas, diskon, total, metode pembayaran, dan status pembayaran.
9. **Dashboard, Analytics & Report** — ringkasan pasien, appointment, antrean, penitipan, stok, vaksin, pendapatan, layanan teratas, dan transaksi.

## 4. Alur penggunaan yang disarankan

1. Tambahkan dokter dan data pemilik/hewan.
2. Periksa katalog layanan. Gunakan tombol **Edit** pada baris layanan untuk mengubah harga/durasi/nama/kategori, atau **Nonaktifkan** agar layanan tidak tersedia untuk transaksi baru. Layanan awal dari database juga dapat diedit.
3. Buat appointment; jadwal dokter akan divalidasi terhadap appointment lain.
4. Catat pemeriksaan di halaman Rekam Medis & Vaksin.
5. Tambahkan obat dan batch persediaan sebelum mencatat pemakaian FEFO.
6. Buat reservasi pet hotel lalu gunakan tombol Check-in / Check-out sesuai proses.
7. Setelah appointment berstatus **Selesai**, Owner membuat tagihan melalui panel **Appointment selesai — siap dibuatkan tagihan** di halaman Appointment & Antrean. Layanan dan tarif terisi dari appointment, lalu invoice otomatis terhubung ke Customer pemilik hewan.
8. Customer melihat rincian tagihan pada **Tagihan Saya**. Owner memperbarui status menjadi **Lunas** setelah pembayaran diterima.
9. Periksa laporan dan rekomendasi pengadaan pada Dashboard atau Inventaris.

## 5. Konsep OOP

- **Encapsulation**: atribut internal pada model `Hewan` dan interaksi database dipusatkan pada service.
- **Inheritance**: `Kucing`, `Anjing`, dan `Kelinci` mewarisi `Hewan`.
- **Abstraction**: `Layanan` merupakan abstract base class.
- **Polymorphism**: jenis layanan mengimplementasikan method `hitung_biaya()`.
- **Separation of concerns**: GUI (`app.py`), business logic (`services.py`), algoritma (`algorithms.py`), model (`models.py`), database (`database.py`) dipisah.

## 6. Batasan dan catatan

- Prediksi stok adalah **forecast sederhana berbasis rata-rata pemakaian**, bukan AI atau machine learning.
- Antrean prioritas merupakan pengurutan administratif; prioritas klinis harus ditentukan petugas medis, bukan sistem mendiagnosis kondisi hewan.
- Alokasi kandang memakai aturan kecocokan jenis/ukuran dan kapasitas reservasi, bukan penilaian perilaku atau kesehatan hewan.
- Prototipe ini untuk pembelajaran dan demonstrasi akademik, bukan pengganti rekam medis atau keputusan klinis profesional.
- Untuk versi produksi, diperlukan autentikasi/otorisasi, audit log, backup, dan pengujian keamanan tambahan.

## 7. Pengujian

```bash
python -m unittest discover -s tests -v
```


## 8. Login dan peran pengguna

Aplikasi menyediakan tiga portal yang berbeda:

- **Pemilik Klinik (Owner/Admin)**: mengelola seluruh data klinik, dokter, appointment, rekam medis, pet hotel, inventaris, layanan, transaksi, dan laporan.
- **Dokter**: melihat appointment yang ditugaskan kepadanya, memperbarui status pemeriksaan, serta membuat rekam medis yang terhubung ke appointment tersebut.
- **Customer**: mendaftarkan akun, mengelola hewan miliknya, mengajukan appointment, melihat riwayat medis/vaksin, memesan penitipan, dan melihat tagihannya sendiri.

### Akun demo pemilik klinik
- Username: `admin`
- Password: `12345678`

Akun demo owner dibuat otomatis jika database belum memiliki akun owner. Customer membuat akun melalui tombol **Daftar sebagai Customer** pada halaman login.

Password disimpan sebagai hash PBKDF2-HMAC-SHA256 dengan salt acak; password asli tidak disimpan. Untuk penggunaan selain demo akademik, ganti password awal owner dan gunakan praktik keamanan tambahan.

## 9. Registrasi customer

Halaman registrasi menggunakan form yang dapat di-scroll agar seluruh field dan tombol tetap dapat dijangkau pada laptop dengan layar lebih pendek atau pengaturan display scaling yang besar.

Field yang tersedia:
- Nama lengkap
- Nomor telepon
- Email
- Username
- Password
- Konfirmasi password

Tombol **Konfirmasi & Buat Akun** akan memeriksa field wajib, panjang password minimal 8 karakter, serta kecocokan password dan konfirmasi. Jika berhasil, akun customer disimpan dan aplikasi kembali ke halaman login.


## 10. Photo-rich UI redesign

Tampilan diarahkan menjadi **Dribbble-inspired Veterinary Workspace**: sidebar teal gelap, workspace putih dan mint, kartu statistik pastel, panel membulat, tipografi Segoe UI, serta fotografi klinik dan hewan. Dashboard Owner memiliki banner dokter/hewan, aksi cepat, KPI, tren pendapatan, appointment hari ini, pengingat, dan layanan terlaris. Beranda Customer dan halaman daftar hewan juga menampilkan kartu foto untuk memberi konteks visual pada data pasien.

Desain ini merupakan adaptasi desktop PawCare+ yang terinspirasi komposisi dashboard Dribbble. Ini bukan salinan persis karya atau aset Dribbble.
## 11. Login dokter dan akun akses

Owner dapat menambahkan dokter beserta username dan password melalui menu **Appointment & Antrean → Tambah Dokter**. Untuk profil dokter yang sudah ada, gunakan tabel **Akun akses dokter → Buat Akun**. Password minimal 8 karakter dan akan disimpan dalam bentuk hash.

Dokter masuk melalui tombol **Login Khusus Dokter** pada halaman login utama. Portal dokter hanya menampilkan appointment yang terhubung dengan ID dokternya. Rekam medis yang dibuat dari portal dokter harus terkait dengan appointment dokter tersebut.

Database demo baru akan menyiapkan satu profil jadwal contoh, **dr. Ani Pratama**, agar pilihan dokter tersedia untuk pengajuan appointment. Owner tetap perlu membuat akun login dokter melalui halaman Appointment & Antrean. Customer juga harus mendaftarkan minimal satu hewan sebelum dapat mengajukan appointment.

## 12. Infografis tren penjualan

Menu **Owner → Laporan** menggunakan tampilan *Sales Intelligence* yang berbeda dari tabel laporan biasa. Bagian ini menampilkan:

- Banner ringkasan penjualan dan persentase pertumbuhan dibanding bulan sebelumnya.
- Empat kartu KPI: penjualan bulan ini, total periode, rata-rata nilai transaksi, dan bulan terbaik.
- Grafik garis dengan area berwarna, label nilai, sumbu Rupiah, serta pilihan interaktif **6 Bulan / 12 Bulan**.
- Peringkat layanan terlaris dengan progress bar, pendapatan, dan jumlah layanan terjual.
- Sorotan bisnis dan tabel riwayat transaksi.

Seluruh perhitungan tren hanya memasukkan transaksi dengan status **Lunas**. Transaksi belum dibayar tetap terlihat di riwayat, tetapi tidak dihitung sebagai pendapatan penjualan. Untuk memastikan tampilan terbaru terlihat, ekstrak ZIP versi terbaru ke folder baru dan jalankan `python main.py` dari folder tersebut; jangan membuka shortcut atau salinan folder versi lama.

## Tagihan otomatis dari appointment

Customer mengajukan appointment; setelah status appointment menjadi **Selesai**, Owner dapat membuat tagihan dari panel appointment selesai. Layanan dan harga diambil otomatis dari appointment, transaksi ditautkan ke owner hewan, lalu muncul di **Tagihan Saya**. Satu appointment hanya dapat memiliki satu tagihan. Transaksi manual tetap didukung.

## 13. Sistem visual PawCare+

- **Sidebar teal gelap** menampilkan identitas PawCare+, navigasi sesuai peran, status menu aktif, kartu foto, dan profil pengguna.
- **Workspace header** menampilkan nama halaman, pencarian global pasien/hewan/transaksi, tanggal, peran, refresh, dan logout.
- **Dashboard foto** menampilkan hero klinik, aksi cepat, KPI, chart pendapatan, agenda pasien dengan thumbnail hewan, pengingat, dan peringkat layanan.
- **Customer portal** menampilkan galeri hewan, appointment, dan pengingat vaksin dengan aset foto lokal.
- **Doctor portal** memakai banner foto klinik yang konsisten dengan dashboard Owner.

Login juga dilengkapi panel foto klinik. Palet menggunakan deep teal, mint, putih, serta aksen lavender, peach, dan sky-blue.

## 11. Perbaikan layar kosong setelah login

Build ini menggunakan satu `CTkScrollableFrame` yang tetap hidup selama workspace terbuka. Semua halaman dirender di dalam `CTkFrame` biasa yang menjadi child dari viewport tersebut. Saat pengguna berpindah halaman, aplikasi hanya menghapus widget di dalam frame halaman; Canvas dan Scrollbar internal milik `CTkScrollableFrame` tidak dihancurkan atau dibuat ulang. Jika suatu halaman mengalami exception, aplikasi menampilkan kartu error dan tombol muat ulang, sedangkan detail traceback tetap tersedia di terminal.


## 14. Perbaikan lanjutan workspace kosong

Perbaikan lanjutan menghindari penghancuran `CTkScrollableFrame` segera setelah dibuat saat login. Viewport scroll dibuat satu kali di `_build_shell`; setiap halaman memakai container `CTkFrame` turunan yang isinya dibersihkan saat navigasi. Ini menjaga widget Canvas/Scrollbar internal CustomTkinter tetap terpasang dan menghindari race saat UI baru selesai dibangun.

First page now loads after the Tk/CustomTkinter workspace has been mapped (short `after` callback). The scroll viewport is created once, and only the regular page container is cleared on navigation.

### Fix navigasi layar kosong (15 Desember 2026)

Versi ini memperbaiki error CustomTkinter ketika tombol navigasi diperbarui:
`ValueError: transparency is not allowed for this attribute`.
Atribut `border_color` tombol menu yang tidak aktif sekarang menggunakan warna putih
sidebar (`COLORS["white"]`) sebagai pengganti nilai `transparent` yang tidak didukung.

Jika mempertahankan data, cadangkan `pawcare.db` lalu salin database lama ke folder
versi baru sebelum menjalankan `python main.py`.


## Pembaruan visual foto

Dashboard PawCare+ menggunakan aset foto lokal di folder `assets/images/` sehingga foto hewan dan banner klinik tetap tampil tanpa koneksi internet. Aset tersebut dipakai pada dashboard Owner, kartu hewan, antrean appointment, dan beranda Customer. GUI tetap menggunakan CustomTkinter; `tkinter.Canvas` hanya digunakan sebagai permukaan gambar untuk grafik pendapatan.

Jangan memindahkan file gambar keluar dari folder `assets/images/` karena aplikasi memuatnya menggunakan path relatif terhadap folder proyek.


## 15. Aset foto lokal

Aplikasi menyertakan foto klinik dan foto ilustratif hewan di `assets/images/`. Semua gambar dimuat dari direktori proyek menggunakan `PIL` dan ditampilkan melalui `CTkImage`, sehingga tidak memerlukan koneksi internet. Aset foto hewan merupakan foto contoh untuk memperkaya tampilan, bukan foto aktual hewan milik Customer. Jangan memindahkan atau mengganti nama file di direktori tersebut kecuali pemanggilannya di `pawcare/app.py` ikut diperbarui.
