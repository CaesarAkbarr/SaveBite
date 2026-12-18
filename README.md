<div align="center">

# 🥐 SaveBite
### *Selamatkan Surplus, Nikmati Lebih Hemat.*

Platform web *hyper-local* berbasis **Click-and-Collect** yang menghubungkan UMKM *bakery* & produsen bakpia di Yogyakarta dengan konsumen sekitar untuk menyelamatkan produk surplus layak konsumsi dengan diskon **50%–70%**.

![Python](https://img.shields.io/badge/Python-3776AB?style=for-the-badge&logo=python&logoColor=white)
![Flask](https://img.shields.io/badge/Flask-000000?style=for-the-badge&logo=flask&logoColor=white)
![SQLite](https://img.shields.io/badge/SQLite-07405E?style=for-the-badge&logo=sqlite&logoColor=white)
![HTML5](https://img.shields.io/badge/HTML5-E34F26?style=for-the-badge&logo=html5&logoColor=white)
![CSS3](https://img.shields.io/badge/CSS3-1572B6?style=for-the-badge&logo=css3&logoColor=white)
![JavaScript](https://img.shields.io/badge/JavaScript-F7DF1E?style=for-the-badge&logo=javascript&logoColor=black)

<p>
  <img src="[https://img.shields.io/badge/Event-Growpath%20Expo%20Season%204-orange?style=flat-square](https://img.shields.io/badge/Event-Growpath%20Expo%20Season%204-orange?style=flat-square)" alt="Event" />
  <img src="[https://img.shields.io/badge/Theme-Jagadhita%20Adhikarya-brown?style=flat-square](https://img.shields.io/badge/Theme-Jagadhita%20Adhikarya-brown?style=flat-square)" alt="Theme" />
  <img src="[https://img.shields.io/badge/Location-Yogyakarta-red?style=flat-square](https://img.shields.io/badge/Location-Yogyakarta-red?style=flat-square)" alt="Location" />
</p>

</div>

---

## 💡 Kenapa SaveBite Ada?

| 🚨 Masalah | ✨ Solusi SaveBite |
| :--- | :--- |
| Roti segar & bakpia basah sering tidak habis terjual menjelang toko tutup dan berpotensi menjadi *food waste*. | Jembatan digital *real-time* yang mempertemukan surplus produk *bakery* lokal dengan konsumen sekitar sebelum toko tutup. |
| Mahasiswa & konsumen mencari makanan berkualitas dengan harga ramah kantong di malam hari. | Diskon spesial **50%–70%** dengan sistem **Click-and-Collect** — tanpa ongkir, tanpa menunggu kurir. |

> **Catatan:** Produk di SaveBite **bukan** makanan kedaluwarsa atau sisa konsumen, melainkan **produk surplus hari ini** yang sudah diperiksa kelayakannya.

---

## 🔄 Cara Kerja SaveBite

```text
[1. Mitra Input Stok] ──► [2. Pesan Lewat Web] ──► [3. Ambil di Kasir]
```

1. **Mitra Input Stok (`20.00–21.30 WIB`):** Toko *bakery* atau produsen bakpia mengunggah stok sisa layak konsumsi beserta harga diskon **50%–70%** lewat *dashboard* mitra.
2. **Pesan Lewat Web:** Konsumen memilih paket produk surplus di sekitar lokasi mereka dan memesan secara *online* untuk mendapatkan **kode *booking* unik**.
3. **Ambil di Kasir (*Self Pick-up*):** Konsumen datang langsung ke toko sebelum jam tutup, tunjukkan kode *booking*, bayar, dan bawa pulang pesanannya!

---

## ✨ Fitur Utama

- **🛍️ Katalog Surplus Real-Time** — Daftar produk *bakery* & bakpia yang tersedia hari ini lengkap dengan potongan harga.
- **🔐 Sistem Kode Booking** — Verifikasi pengambilan pesanan langsung di kasir menggunakan kode unik agar transaksi aman.
- **📊 Dashboard Mitra** — Pengelolaan stok surplus dan pemantauan transaksi harian yang praktis bagi pelaku UMKM.
- **⚡ Model Click-and-Collect** — Pesan online, ambil langsung di toko tanpa biaya ongkos kirim.

---

## 🛠️ Tech Stack

- **Backend:** Python (Flask)
- **Database:** SQLite
- **Frontend:** HTML, CSS, JavaScript

---

## 🚀 Instalasi & Cara Menjalankan

### 1. Prasyarat
- **Python 3.10+** (disarankan menggunakan `venv` atau `uv`)
- **Git**

### 2. Clone Repository
```bash
git clone https://github.com/CaesarAkbarr/SaveBite.git
cd SaveBite
```

### 3. Buat & Aktifkan Virtual Environment

* **Linux / Arch (Fish shell):**
  ```fish
  python -m venv .venv
  source .venv/bin/activate.fish
  ```
* **Linux / macOS (Bash/Zsh):**
  ```bash
  python3 -m venv .venv
  source .venv/bin/activate
  ```
* **Windows (PowerShell):**
  ```powershell
  python -m venv .venv
  .venv\Scripts\Activate.ps1
  ```

### 4. Install Dependencies
```bash
pip install -r requirements.txt
```
*(Jika menggunakan `uv`: `uv pip install -r requirements.txt`)*

---

## 🗄️ Setup Database (SQLite)

SaveBite menggunakan **SQLite** sehingga tidak memerlukan instalasi server database terpisah.

* **Jika file `schema.sql` tersedia:**
  ```bash
  sqlite3 savebite.db < schema.sql
  ```
  *(Sesuaikan nama file `.db` dengan konfigurasi di aplikasi Flask-mu)*

* **Jika menggunakan script inisialisasi Python (misalnya `init_db.py` atau otomatis saat app dijalankan):**
  ```bash
  python init_db.py
  ```

* **Contoh Pengecekan Isi Database via Terminal:**
  ```bash
  sqlite3 savebite.db
  ```
  Di dalam prompt SQLite, jalankan:
  ```sql
  .tables
  SELECT * FROM users;
  .quit
  ```

---

## ▶️ Menjalankan Aplikasi

Jalankan server Flask lokal:
```bash
python app.py
```
*(Atau menggunakan perintah Flask CLI: `flask run --debug`)*

Buka browser dan akses alamat berikut:
```text
http://127.0.0.1:5000
```

---

## 👥 Tim Pengembang — SI-ntax Error 404

Dikembangkan oleh mahasiswa **Program Studi D3 Sistem Informasi**, **Universitas Teknologi Yogyakarta (UTY)** untuk **Growpath Expo Season 4** (*2026–2027*).

---

<div align="center">
  <sub><i>Membawa semangat <b>Jagadhita Adhikarya</b> — Inovasi Digital untuk Food Rescue & Smart Tourism Yogyakarta.</i></sub>
</div>
