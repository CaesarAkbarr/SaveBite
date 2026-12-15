import sqlite3
import random
import string

DB_NAME = "savebite.db"

def get_db():
    conn = sqlite3.connect(DB_NAME)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    conn = get_db()
    cur = conn.cursor()

    # 1. Tabel Mitra (Toko Bakpia & Bakery)
    cur.execute("""
    CREATE TABLE IF NOT EXISTS mitra (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        nama_toko TEXT NOT NULL,
        kategori TEXT NOT NULL,
        alamat TEXT NOT NULL,
        jam_tutup TEXT NOT NULL
    )
    """)

    # 2. Tabel Produk Surplus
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

    # 3. Tabel Transaksi Booking
    cur.execute("""
    CREATE TABLE IF NOT EXISTS transaksi_booking (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        kode_booking TEXT UNIQUE NOT NULL,
        produk_id INTEGER NOT NULL,
        nama_pembeli TEXT NOT NULL,
        jumlah INTEGER NOT NULL,
        total_bayar INTEGER NOT NULL,
        status TEXT DEFAULT 'MENUNGGU_AMBIL',
        FOREIGN KEY (produk_id) REFERENCES produk_surplus(id)
    )
    """)

    # Seed data awal jika tabel mitra masih kosong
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

    conn.commit()
    conn.close()

def generate_kode_booking():
    angka = ''.join(random.choices(string.digits, k=4))
    return f"SB-{angka}"
