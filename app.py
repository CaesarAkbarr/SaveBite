from flask import Flask, render_template, request, redirect, url_for, flash
from db import get_db, init_db, generate_kode_booking

app = Flask(__name__)
app.secret_key = "savebite-uty-growpath-secret"

# Inisialisasi database & seed data otomatis saat app jalan
init_db()

# 1. HALAMAN KATALOG FLASH SALE (PEMBELI)
@app.route("/")
def index():
    kategori = request.args.get("kategori", "Semua")
    conn = get_db()

    query = """
        SELECT p.*, m.nama_toko, m.kategori, m.alamat
        FROM produk_surplus p
        JOIN mitra m ON p.mitra_id = m.id
        WHERE p.stok > 0
    """
    params = []
    if kategori in ["Bakpia", "Bakery"]:
        query += " AND m.kategori = ?"
        params.append(kategori)

    produk_list = conn.execute(query, params).fetchall()
    conn.close()
    return render_template("index.html", produk_list=produk_list, kategori_aktif=kategori)

# 2. PROSES BOOKING PRODUK OLEH PEMBELI
@app.route("/book/<int:produk_id>", methods=["POST"])
def book_produk(produk_id):
    nama_pembeli = request.form.get("nama_pembeli", "Mahasiswa UTY").strip()
    jumlah = int(request.form.get("jumlah", 1))

    conn = get_db()
    produk = conn.execute("SELECT * FROM produk_surplus WHERE id = ?", (produk_id,)).fetchone()

    if not produk or produk["stok"] < jumlah:
        conn.close()
        flash("Maaf, stok produk tidak mencukupi atau sudah habis!", "danger")
        return redirect(url_for("index"))

    total_bayar = produk["harga_diskon"] * jumlah
    kode = generate_kode_booking()

    # Kurangi stok & simpan transaksi
    conn.execute("UPDATE produk_surplus SET stok = stok - ? WHERE id = ?", (jumlah, produk_id))
    conn.execute(
        """INSERT INTO transaksi_booking (kode_booking, produk_id, nama_pembeli, jumlah, total_bayar)
           VALUES (?, ?, ?, ?, ?)""",
        (kode, produk_id, nama_pembeli, jumlah, total_bayar)
    )
    conn.commit()
    conn.close()

    return redirect(url_for("detail_booking", kode_booking=kode))

# 3. HALAMAN BUKTI KODE BOOKING KASIR
@app.route("/booking/<kode_booking>")
def detail_booking(kode_booking):
    conn = get_db()
    transaksi = conn.execute("""
        SELECT t.*, p.nama_produk, p.batas_ambil, m.nama_toko, m.alamat
        FROM transaksi_booking t
        JOIN produk_surplus p ON t.produk_id = p.id
        JOIN mitra m ON t.mitra_id = m.id
        WHERE t.kode_booking = ?
    """, (kode_booking,)).fetchone()
    conn.close()

    if not transaksi:
        return "Kode booking tidak ditemukan", 404

    return render_template("booking.html", transaksi=transaksi)

# 4. HALAMAN DASHBOARD MITRA (INPUT STOK & VERIFIKASI KODE)
@app.route("/mitra", methods=["GET", "POST"])
def mitra_dashboard():
    conn = get_db()

    if request.method == "POST":
        mitra_id = int(request.form["mitra_id"])
        nama_produk = request.form["nama_produk"]
        harga_normal = int(request.form["harga_normal"])
        diskon_persen = int(request.form["diskon_persen"])
        stok = int(request.form["stok"])
        batas_ambil = request.form["batas_ambil"]

        harga_diskon = int(harga_normal * (100 - diskon_persen) / 100)

        conn.execute(
            """INSERT INTO produk_surplus 
               (mitra_id, nama_produk, harga_normal, diskon_persen, harga_diskon, stok, batas_ambil)
               VALUES (?, ?, ?, ?, ?, ?, ?)""",
            (mitra_id, nama_produk, harga_normal, diskon_persen, harga_diskon, stok, batas_ambil)
        )
        conn.commit()
        flash("Stok surplus berhasil ditambahkan ke etalase!", "success")
        return redirect(url_for("mitra_dashboard"))

    mitra_list = conn.execute("SELECT * FROM mitra").fetchall()
    booking_list = conn.execute("""
        SELECT t.*, p.nama_produk, m.nama_toko
        FROM transaksi_booking t
        JOIN produk_surplus p ON t.produk_id = p.id
        JOIN mitra m ON t.mitra_id = m.id
        ORDER BY t.id DESC
    """).fetchall()
    conn.close()

    return render_template("mitra_dashboard.html", mitra_list=mitra_list, booking_list=booking_list)

# 5. VERIFIKASI PENGAMBILAN DI KASIR OLEH MITRA
@app.route("/mitra/verifikasi/<kode_booking>", methods=["POST"])
def verifikasi_booking(kode_booking):
    conn = get_db()
    conn.execute(
        "UPDATE transaksi_booking SET status = 'SELESAI_DIAMBIL' WHERE kode_booking = ?",
        (kode_booking,)
    )
    conn.commit()
    conn.close()
    flash(f"Pesanan {kode_booking} berhasil diverifikasi selesai!", "success")
    return redirect(url_for("mitra_dashboard"))

if __name__ == "__main__":
    app.run(debug=True)
