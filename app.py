import os
from functools import wraps
from flask import Flask, render_template, request, redirect, url_for, flash, session
from werkzeug.security import generate_password_hash, check_password_hash
from db import get_db, init_db, generate_kode_booking

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", "savebite-uty-growpath-secret-key")
app.config["SESSION_COOKIE_HTTPONLY"] = True
app.config["SESSION_COOKIE_SAMESITE"] = "Lax"

init_db()

def login_required(role=None):
    def decorator(f):
        @wraps(f)
        def wrapper(*args, **kwargs):
            if "user_id" not in session:
                flash("Silakan login terlebih dahulu.", "warning")
                return redirect(url_for("login"))
            if role and session.get("role") != role:
                flash("Akses ditolak! Halaman ini khusus akun Mitra.", "danger")
                return redirect(url_for("index"))
            return f(*args, **kwargs)
        return wrapper
    return decorator

# --- AUTHENTICATION (USERNAME ONLY) ---
@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        username = request.form.get("username", "").strip().lower()
        nama_lengkap = request.form.get("nama_lengkap", "").strip()
        password = request.form.get("password", "")
        role = request.form.get("role", "pembeli")
        mitra_id = request.form.get("mitra_id") if role == "mitra" else None

        if not username or not nama_lengkap or len(password) < 4:
            flash("Lengkapi data dan pastikan password minimal 4 karakter.", "danger")
            return redirect(url_for("register"))

        if role == "mitra" and not mitra_id:
            flash("Akun Mitra wajib memilih toko terlebih dahulu.", "danger")
            return redirect(url_for("register"))

        conn = get_db()
        existing = conn.execute("SELECT id FROM users WHERE username = ?", (username,)).fetchone()
        if existing:
            conn.close()
            flash("Username sudah dipakai, silakan pilih username lain.", "danger")
            return redirect(url_for("register"))

        conn.execute(
            "INSERT INTO users (username, password_hash, nama_lengkap, role, mitra_id) VALUES (?, ?, ?, ?, ?)",
            (username, generate_password_hash(password), nama_lengkap, role, mitra_id)
        )
        conn.commit()
        conn.close()
        flash("Registrasi berhasil! Silakan login menggunakan username Anda.", "success")
        return redirect(url_for("login"))

    conn = get_db()
    mitra_list = conn.execute("SELECT * FROM mitra").fetchall()
    conn.close()
    return render_template("register.html", mitra_list=mitra_list)

@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        username = request.form.get("username", "").strip().lower()
        password = request.form.get("password", "")

        conn = get_db()
        user = conn.execute("SELECT * FROM users WHERE username = ?", (username,)).fetchone()
        conn.close()

        if user and check_password_hash(user["password_hash"], password):
            session.clear()
            session["user_id"] = user["id"]
            session["username"] = user["username"]
            session["nama_lengkap"] = user["nama_lengkap"]
            session["role"] = user["role"]
            session["mitra_id"] = user["mitra_id"]

            flash(f"Selamat datang, {user['nama_lengkap']}!", "success")
            if user["role"] == "mitra":
                return redirect(url_for("mitra_dashboard"))
            return redirect(url_for("index"))

        flash("Username atau password salah.", "danger")
        return redirect(url_for("login"))

    return render_template("login.html")

@app.route("/logout")
def logout():
    session.clear()
    flash("Anda telah logout.", "info")
    return redirect(url_for("index"))

# --- KATALOG & BOOKING ---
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

@app.route("/book/<int:produk_id>", methods=["POST"])
@login_required()
def book_produk(produk_id):
    nama_pembeli = session.get("nama_lengkap", "Pembeli SaveBite")
    try:
        jumlah = int(request.form.get("jumlah", 1))
    except ValueError:
        jumlah = 0

    if jumlah < 1:
        flash("Jumlah pesanan minimal 1 item.", "danger")
        return redirect(url_for("index"))

    conn = get_db()
    produk = conn.execute("SELECT * FROM produk_surplus WHERE id = ?", (produk_id,)).fetchone()

    if not produk or produk["stok"] < jumlah:
        conn.close()
        flash("Maaf, stok produk tidak mencukupi atau sudah habis!", "danger")
        return redirect(url_for("index"))

    total_bayar = produk["harga_diskon"] * jumlah
    kode = generate_kode_booking()

    conn.execute("UPDATE produk_surplus SET stok = stok - ? WHERE id = ?", (jumlah, produk_id))
    conn.execute(
        """INSERT INTO transaksi_booking (kode_booking, produk_id, user_id, nama_pembeli, jumlah, total_bayar)
           VALUES (?, ?, ?, ?, ?, ?)""",
        (kode, produk_id, session["user_id"], nama_pembeli, jumlah, total_bayar)
    )
    conn.commit()
    conn.close()

    return redirect(url_for("detail_booking", kode_booking=kode))

@app.route("/booking/<kode_booking>")
@login_required()
def detail_booking(kode_booking):
    conn = get_db()
    # Anti-IDOR: hanya pemilik transaksi yang bisa melihat bukti booking-nya
    transaksi = conn.execute("""
        SELECT t.*, p.nama_produk, p.batas_ambil, m.nama_toko, m.alamat
        FROM transaksi_booking t
        JOIN produk_surplus p ON t.produk_id = p.id
        JOIN mitra m ON p.mitra_id = m.id
        WHERE t.kode_booking = ? AND t.user_id = ?
    """, (kode_booking, session["user_id"])).fetchone()
    conn.close()

    if not transaksi:
        flash("Kode booking tidak ditemukan atau bukan milik akun Anda.", "danger")
        return redirect(url_for("index"))

    return render_template("booking.html", transaksi=transaksi)

# --- DASHBOARD MITRA ---
@app.route("/mitra", methods=["GET", "POST"])
@login_required(role="mitra")
def mitra_dashboard():
    conn = get_db()
    mitra_id = session["mitra_id"]

    if request.method == "POST":
        nama_produk = request.form.get("nama_produk", "").strip()
        try:
            harga_normal = int(request.form["harga_normal"])
            diskon_persen = int(request.form["diskon_persen"])
            stok = int(request.form["stok"])
        except (ValueError, KeyError):
            conn.close()
            flash("Input harga, diskon, dan stok harus berupa angka valid.", "danger")
            return redirect(url_for("mitra_dashboard"))

        batas_ambil = request.form.get("batas_ambil", "21:30").strip()

        if not nama_produk or harga_normal < 1000 or not (1 <= diskon_persen <= 99) or stok < 1:
            conn.close()
            flash("Data produk tidak valid (diskon 1-99%, stok minimal 1).", "danger")
            return redirect(url_for("mitra_dashboard"))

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

    toko = conn.execute("SELECT * FROM mitra WHERE id = ?", (mitra_id,)).fetchone()
    booking_list = conn.execute("""
        SELECT t.*, p.nama_produk
        FROM transaksi_booking t
        JOIN produk_surplus p ON t.produk_id = p.id
        WHERE p.mitra_id = ?
        ORDER BY t.id DESC
    """, (mitra_id,)).fetchall()
    conn.close()

    return render_template("mitra_dashboard.html", toko=toko, booking_list=booking_list)

@app.route("/mitra/verifikasi/<kode_booking>", methods=["POST"])
@login_required(role="mitra")
def verifikasi_booking(kode_booking):
    conn = get_db()
    # Anti-IDOR: pastikan kode booking milik toko mitra yang sedang login
    cek = conn.execute("""
        SELECT t.id FROM transaksi_booking t
        JOIN produk_surplus p ON t.produk_id = p.id
        WHERE t.kode_booking = ? AND p.mitra_id = ?
    """, (kode_booking, session["mitra_id"])).fetchone()

    if not cek:
        conn.close()
        flash("Pesanan tidak ditemukan untuk toko Anda.", "danger")
        return redirect(url_for("mitra_dashboard"))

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
