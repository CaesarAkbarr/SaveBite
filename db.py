import os
import sqlite3
import random
import string
from werkzeug.security import generate_password_hash

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_NAME = os.environ.get("DB_NAME", os.path.join(BASE_DIR, "savebite.db"))

def get_db():
    conn = sqlite3.connect(DB_NAME)
    conn.execute("PRAGMA foreign_keys=ON")
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    conn = get_db()
    cur = conn.cursor()

    # 1. Tabel Users (ditambah status_akun: 'ACTIVE' atau 'PENDING')
    cur.execute("""
    CREATE TABLE IF NOT EXISTS users (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        username TEXT UNIQUE NOT NULL,
        password_hash TEXT NOT NULL,
        nama_lengkap TEXT NOT NULL,
        role TEXT NOT NULL DEFAULT 'pembeli',
        mitra_id INTEGER NULL,
        status_akun TEXT NOT NULL DEFAULT 'ACTIVE',
        FOREIGN KEY (mitra_id) REFERENCES mitra(id)
    )
    """)

    # 2. Tabel Mitra
    cur.execute("""
    CREATE TABLE IF NOT EXISTS mitra (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        nama_toko TEXT NOT NULL,
        kategori TEXT NOT NULL,
        alamat TEXT NOT NULL,
        jam_tutup TEXT NOT NULL
    )
    """)

    # 3. Tabel Produk Surplus
    cur.execute("""
    CREATE TABLE IF NOT EXISTS produk_surplus (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        mitra_id INTEGER NOT NULL,
        nama_produk TEXT NOT NULL,
        harga_normal INTEGER NOT NULL,
        diskon_persen INTEGER NOT NULL,
        harga_diskon INTEGER NOT NULL,
        stok INTEGER NOT NULL,
        batas_ambil TEXT NOT NULL,
        gambar TEXT DEFAULT 'default.jpg',
        FOREIGN KEY (mitra_id) REFERENCES mitra(id)
    )
    """)

    # 4. Tabel Transaksi Booking (ditambah created_at & konsistensi status 'MENUNGGU AMBIL')
    cur.execute("""
    CREATE TABLE IF NOT EXISTS transaksi_booking (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        kode_booking TEXT UNIQUE NOT NULL,
        produk_id INTEGER NOT NULL,
        user_id INTEGER NULL,
        nama_pembeli TEXT NOT NULL,
        jumlah INTEGER NOT NULL,
        total_bayar INTEGER NOT NULL,
        status TEXT DEFAULT 'MENUNGGU AMBIL',
        created_at TEXT DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (produk_id) REFERENCES produk_surplus(id),
        FOREIGN KEY (user_id) REFERENCES users(id)
    )
    """)

    # Seed data awal jika mitra masih kosong
    cur.execute("SELECT COUNT(*) FROM mitra")
    if cur.fetchone()[0] == 0:
        mitra_awal = [
            ("Bakpia Pathan", "Bakpia", "Jl. Parangtritis KM 4.5, Sewon", "21:30"),
            ("Bakpia Kurnia Sari", "Bakpia", "Jl. Glagahsari No. 91, Umbulharjo", "21:00"),
            ("Parsley Bakery", "Bakery", "Jl. Kaliurang KM 5.3, Sleman", "21:30"),
            ("Circles Bakery", "Bakery", "Jl. Gejayan / Affandi, Depok", "21:00"),
        ]
        cur.executemany(
            "INSERT INTO mitra (nama_toko, kategori, alamat, jam_tutup) VALUES (?, ?, ?, ?)",
            mitra_awal
        )

        produk_awal = [
            (1, "Bakpia Kumbu Hitam Basah (Isi 15)", 45000, 60, 18000, 5, "21:30", "bakpia_kumbu.jpg"),
            (2, "Bakpia Keju Susu Premium (Isi 15)", 50000, 50, 25000, 4, "21:00", "bakpia_keju.jpg"),
            (3, "Paket Mix 3 Roti Manis & Croissant", 36000, 65, 12600, 6, "21:30", "roti_mix.jpg"),
            (4, "Sourdough & Cinnamon Roll Box", 40000, 70, 12000, 3, "21:00", "cinnamon_roll.jpg"),
        ]
        cur.executemany(
            """INSERT INTO produk_surplus 
               (mitra_id, nama_produk, harga_normal, diskon_persen, harga_diskon, stok, batas_ambil, gambar) 
               VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
            produk_awal
        )

        # Seed akun demo (semua berstatus ACTIVE, password: 123456)
        users_awal = [
            ("fafa", generate_password_hash("123456"), "Fafa (Mahasiswa UTY)", "pembeli", None, "ACTIVE"),
            ("admin_pathan", generate_password_hash("123456"), "Kasir Bakpia Pathan", "mitra", 1, "ACTIVE"),
            ("admin_parsley", generate_password_hash("123456"), "Admin Parsley Bakery", "mitra", 3, "ACTIVE"),
        ]
        cur.executemany(
            "INSERT INTO users (username, password_hash, nama_lengkap, role, mitra_id, status_akun) VALUES (?, ?, ?, ?, ?, ?)",
            users_awal
        )

    conn.commit()
    conn.close()

def generate_kode_booking(conn=None):
    owns_connection = conn is None
    if owns_connection:
        conn = get_db()
    try:
        while True:
            angka = ''.join(random.choices(string.digits, k=4))
            kode = f"SB-{angka}"
            ada = conn.execute("SELECT id FROM transaksi_booking WHERE kode_booking = ?", (kode,)).fetchone()
            if not ada:
                return kode
    finally:
        if owns_connection:
            conn.close()
