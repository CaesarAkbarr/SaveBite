# Product Requirement Document (PRD): SaveBite

| Metadata | Detail |
| :--- | :--- |
| **Nama Produk Resmi** | **SaveBite** *(Catatan: Menggantikan penamaan lama `SaveBits` dan mengoreksi salah penamaan file PDF sumber)* |
| **Versi Dokumen** | 2.0 — Hybrid PRD (Kontrak As-Is v1.0 + Spesifikasi Hotfix v1.1) |
| **Target Pembaca** | **Internal Tim Pengembang (3 Orang)** — Repositori `CaesarAkbarr/SaveBite` |
| **Tim Pengembang** | SI-ntax Error 404 (D3 Sistem Informasi, Universitas Teknologi Yogyakarta) |
| **Konteks / Event** | UTY Growpath Expo Season 4 (*Vistara Nava Karya*) |
| **Database Final** | **SQLite (`savebite.db`)** — Dikunci hingga demo/expo selesai |
| **Standar Styling** | **Vanilla CSS** (`static/css/style.css`) |

---

## 1. Ringkasan Produk & Pembagian Tim

**SaveBite** adalah platform web *flash sale* makanan *surplus* akhir hari (20:00 – 21:30 WIB) untuk menyelamatkan stok tak terjual dari toko bakpia dan *bakery* lokal di Yogyakarta dengan diskon **50%–70%**. Transaksi menggunakan model *Click & Collect* (pesan di web, bayar & ambil di kasir toko menggunakan kode unik `SB-XXXX`).

### Pembagian Tanggung Jawab & Branch Git
Setiap anggota **wajib** bekerja di *branch* masing-masing dan melakukan `git fetch origin && git merge origin/main` sebelum mulai ngoding:

| Peran | Branch Git | Fokus Area & File yang Dipegang | Status Saat Ini |
| :--- | :--- | :--- | :--- |
| **Dev 1 — Backend & DB** | `feat/backend-flask`, `feat/auth-username` | `app.py`, `db.py`, `requirements.txt`, `.gitignore` | **v1.0 Selesai (Merged di `main`)** |
| **Dev 2 — Frontend Pembeli** | `feat/ui-pembeli` | `templates/base.html`, `templates/index.html`, `templates/booking.html`, `templates/login.html`, `templates/register.html`, `static/js/countdown.js` | **Siap Integrasi v1.0** |
| **Dev 3 — Frontend Mitra & CSS** | `feat/ui-mitra-css` | `templates/mitra_dashboard.html`, `static/css/style.css`, `static/img/` | **Siap Integrasi v1.0** |

---

## 2. Kontrak Sistem v1.0 (As-Is — Sudah Tersedia di `main`)

Bagian ini adalah **sumber kebenaran tunggal (*Single Source of Truth*)** bagi tim *frontend* untuk langsung membangun antarmuka tanpa perlu menunggu perubahan *backend*.

### 2.1. Tech Stack & Aset Wajib v1.0
* **Backend:** Python 3.12 + Flask `3.1.0` (Server-Side Rendering via Jinja2 + Flask Session).
* **Database:** SQLite (`savebite.db`), otomatis terbentuk beserta data *seeder* saat `python app.py` dijalankan. File `*.db` diabaikan oleh Git (`.gitignore`).
* **Styling:** Vanilla CSS terpusat di `static/css/style.css` dengan palet warna:
  * Primary (Emerald): `#10B981`
  * Accent (Terracotta): `#FF6B35`
  * Background (Warm Cream): `#FAF6F0`
* **Aset Gambar Statis (`static/img/`):** Untuk v1.0, Dev 3 wajib menyediakan file gambar statis sesuai nama yang sudah dipanggil *seeder* `db.py`:
  * `bakpia_kumbu.jpg`
  * `bakpia_keju.jpg`
  * `roti_mix.jpg`
  * `cinnamon_roll.jpg`
  * `default.jpg` *(fallback untuk produk baru yang diinput mitra di v1.0)*

### 2.2. Akun Demo Bawaan (*Seeder*)
Semua akun demo menggunakan password: **`123456`**
* **Pembeli:** `fafa` (Fafa - Mahasiswa UTY)
* **Mitra Bakpia Pathan (`mitra_id = 1`):** `admin_pathan`
* **Mitra Parsley Bakery (`mitra_id = 3`):** `admin_parsley`

### 2.3. Skema Database SQLite (`db.py`)
1. **`users`**: `id` (PK), `username` (UNIQUE), `password_hash`, `nama_lengkap`, `role` (`'pembeli'` | `'mitra'`), `mitra_id` (FK -> `mitra.id`, NULLABLE).
2. **`mitra`**: `id` (PK), `nama_toko`, `kategori` (`'Bakpia'` | `'Bakery'`), `alamat`, `jam_tutup`.
3. **`produk_surplus`**: `id` (PK), `mitra_id` (FK -> `mitra.id`), `nama_produk`, `harga_normal`, `diskon_persen`, `harga_diskon`, `stok`, `batas_ambil`, `gambar` (DEFAULT `'default.jpg'`).
4. **`transaksi_booking`**: `id` (PK), `kode_booking` (UNIQUE), `produk_id` (FK -> `produk_surplus.id`), `user_id` (FK -> `users.id`), `nama_pembeli`, `jumlah`, `total_bayar`, `status` (DEFAULT `'MENUNGGU AMBIL'`).

### 2.4. Kontrak Endpoint & Variabel Jinja2 (Acuan Frontend)

| Method & Route | Akses | Input Form (`name="..."`) | Template & Variabel yang Dikirim |
| :--- | :--- | :--- | :--- |
| `GET /` | Publik | Query param opsional: `?kategori=Semua\|Bakpia\|Bakery` | `index.html`: `produk_list`, `kategori_aktif` |
| `GET, POST /register` | Publik | `nama_lengkap`, `username`, `password` (min. 4 char), `role`, `mitra_id` (wajib jika `role=mitra`) | `register.html`: `mitra_list` |
| `GET, POST /login` | Publik | `username`, `password` | `login.html` *(Redirect ke `/mitra` jika mitra, `/` jika pembeli)* |
| `GET /logout` | Login | — | Redirect `/` |
| `POST /book/<int:produk_id>` | Login | `jumlah` (integer, `>= 1` dan `<= stok`) | Redirect `/booking/<kode_booking>` |
| `GET /booking/<kode_booking>` | Pemilik | — | `booking.html`: `transaksi` *(Anti-IDOR aktif)* |
| `GET, POST /mitra` | Role `mitra` | `nama_produk`, `harga_normal` (`>= 1000`), `diskon_persen` (`1–99`), `stok` (`>= 1`), `batas_ambil` | `mitra_dashboard.html`: `toko`, `booking_list` |
| `POST /mitra/verifikasi/<kode_booking>` | Role `mitra` | — | Redirect `/mitra` *(Mengubah status jadi `'SELESAI DIAMBIL'`, Anti-IDOR aktif)* |

### 2.5. Lapisan Keamanan yang Sudah Aktif di v1.0
* Password hashing menggunakan `werkzeug.security` (PBKDF2-SHA256).
* Parameterized SQL queries (`?`) untuk mencegah SQL Injection & Jinja2 auto-escaping untuk XSS.
* Konfigurasi cookie sesi `HttpOnly = True` dan `SameSite = "Lax"`.
* Proteksi Anti-IDOR pada `/booking/<kode_booking>` (cek `user_id`) dan `/mitra/verifikasi/<kode_booking>` (cek `mitra_id`).
* Validasi *server-side* untuk mencegah angka negatif pada `jumlah`, `stok`, dan `diskon_persen`.

---

## 3. Audit Teknis & *Known Issues* (Celah di v1.0)

Tim pengembang wajib menyadari keterbatasan berikut pada kode `main` saat ini (untuk ditangani pada **Hotfix v1.1**):

1. **[CRITICAL — Security] *Privilege Escalation* di `/register`:** Siapa pun dapat mendaftar sebagai `role=mitra` dan langsung memilih `mitra_id` toko mana saja tanpa verifikasi.
2. **[HIGH — Reliability] *Race Condition* pada Stok:** Pengecekan stok (`SELECT`) dan pengurangan stok (`UPDATE`) di `/book/<produk_id>` belum *atomic*, berisiko menyebabkan stok minus jika terjadi pemesanan bersamaan.
3. **[HIGH — UX] Kode Booking Hilang Jika Tab Ditutup:** Pembeli belum memiliki halaman riwayat pesanan, sehingga kode `SB-XXXX` tidak bisa dilihat ulang setelah keluar dari halaman struk.
4. **[MEDIUM — Business Logic] Booking *Hit-and-Run*:** Belum ada mekanisme pembatalan otomatis (*Auto-Expired*) jika pembeli tidak mengambil pesanan melewati `batas_ambil`.
5. **[MEDIUM — Reliability] Potensi Crash Kode Duplikat:** `generate_kode_booking()` menghasilkan 4 digit acak tanpa mengecek apakah kode sudah ada di kolom `UNIQUE`.
6. **[MEDIUM — Security] Belum Ada Proteksi CSRF & Hardcoded Fallback:** Form `POST` belum menggunakan token CSRF, `SECRET_KEY` masih memiliki *fallback* teks statis, dan `app.run(debug=True)` masih aktif.
7. **[LOW — Data] Tidak Ada Timestamp:** Tabel `transaksi_booking` belum memiliki kolom `created_at` untuk pencatatan waktu transaksi.

---

## 4. Spesifikasi Hotfix & Roadmap v1.1 (Prioritas Pengembangan Berikutnya)

Dikerjakan setelah integrasi UI v1.0 selesai atau secara paralel di *branch* baru (`feat/hotfix-v1.1`):

### 4.1. Alur *Approval* Mitra (`PENDING` Status)
* **Perubahan DB:** Tambahkan kolom `status_akun TEXT NOT NULL DEFAULT 'ACTIVE'` pada tabel `users`.
* **Aturan Bisnis:**
  * Akun `pembeli` otomatis berstatus `'ACTIVE'`.
  * Akun `mitra` yang mendaftar lewat `/register` otomatis dikunci dengan status `'PENDING'`.
  * Saat mencoba `/login`, akun berstatus `'PENDING'` ditolak dengan pesan *flash*: *"Akun mitra Anda sedang menunggu persetujuan admin."*
* **Mekanisme Approval:** Dilakukan secara manual oleh tim dev melalui SQLite CLI (`UPDATE users SET status_akun = 'ACTIVE' WHERE username = '...';`) — **tidak perlu membuat halaman `/admin`**.

### 4.2. Halaman "Pesanan Saya" (Riwayat Booking Pembeli — Prioritas Tinggi)
* **Endpoint Baru:** `GET /pesanan-saya` (`@login_required()`).
* **Fungsionalitas:** Menampilkan seluruh daftar transaksi milik `session["user_id"]` (diurutkan dari terbaru) lengkap dengan kode `SB-XXXX`, nama produk, nama toko, status, batas jam ambil, dan tautan untuk membuka ulang halaman `/booking/<kode_booking>`.
* **Template Baru:** `templates/pesanan_saya.html` (tautan ditambahkan di navbar `base.html` khusus saat user login).

### 4.3. Mekanisme *Auto-Expired* Booking
* **Perubahan DB:** Tambahkan kolom `created_at TEXT DEFAULT CURRENT_TIMESTAMP` pada `transaksi_booking`.
* **Aturan Bisnis:** Buat fungsi pembantu `cek_expired_booking()` yang dipanggil setiap kali katalog (`/`) atau dashboard mitra (`/mitra`) dimuat:
  * Cari seluruh transaksi berstatus `'MENUNGGU AMBIL'` yang waktu saat ini (WIB) sudah melewati `batas_ambil` produk terkait.
  * Ubah status transaksi menjadi `'KEDALUWARSA'`.
  * Kembalikan `jumlah` pesanan tersebut ke kolom `stok` pada tabel `produk_surplus`.

### 4.4. Upload Foto Produk di Dashboard Mitra
* **Endpoint:** Perbarui `POST /mitra` agar menerima `enctype="multipart/form-data"` dengan input `<input type="file" name="gambar" accept="image/*">`.
* **Validasi Backend:**
  * Sanitasi nama file menggunakan `werkzeug.utils.secure_filename`.
  * Batasi ekstensi hanya `.jpg`, `.jpeg`, `.png`, `.webp` dan ukuran maksimal 2 MB.
  * Simpan file ke folder `static/img/` dan catat nama filenya ke kolom `produk_surplus.gambar` (jika kosong, tetap gunakan `'default.jpg'`).

### 4.5. Tambalan Keamanan & Reliabilitas (*Technical Hardening*)
* **Atomic Stock Update:** Ubah kueri pengurangan stok di `/book/<produk_id>` menjadi:
  `UPDATE produk_surplus SET stok = stok - ? WHERE id = ? AND stok >= ?` lalu cek `cur.rowcount == 0` untuk menolak pesanan jika stok sudah habis direbut.
* **Anti-Duplikat Kode Booking:** Ubah `generate_kode_booking()` agar mengecek keberadaan kode di database (`while` loop) sebelum mengembalikan kode unik.
* **Proteksi CSRF:** Integrasikan `Flask-WTF` (`CSRFProtect`) dan tambahkan `<input type="hidden" name="csrf_token" value="{{ csrf_token() }}">` di seluruh form `POST`.
* **Countdown Timer Aktif:** Lengkapi `static/js/countdown.js` agar menghitung mundur waktu nyata menuju jam tutup *flash sale* (21:30 WIB).