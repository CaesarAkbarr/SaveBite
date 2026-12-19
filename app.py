import os
import uuid
from datetime import datetime
from zoneinfo import ZoneInfo
from functools import wraps
from flask import Flask, render_template, request, redirect, url_for, flash, session
from flask_wtf.csrf import CSRFProtect
from werkzeug.security import generate_password_hash, check_password_hash
from werkzeug.utils import secure_filename
from db import get_db, init_db, generate_kode_booking

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", "savebite-uty-growpath-v1-1-secret")
app.config["SESSION_COOKIE_HTTPONLY"] = True
app.config["SESSION_COOKIE_SAMESITE"] = "Lax"
app.config["MAX_CONTENT_LENGTH"] = 2 * 1024 * 1024  # Batas upload maksimal 2 MB

UPLOAD_FOLDER = os.path.join("static", "img")
ALLOWED_EXTENSIONS = {"jpg", "jpeg", "png", "webp"}
os.makedirs(UPLOAD_FOLDER, exist_ok=True)

csrf = CSRFProtect(app)
init_db()

def allowed_file(filename):
    return "." in filename and filename.rsplit(".", 1)[1].lower() in ALLOWED_EXTENSIONS

# Helper Auto-Expired Booking (berdasarkan waktu WIB / Asia/Jakarta)
def cek_expired_booking():
    now_wib = datetime.now(ZoneInfo("Asia/Jakarta"))
    tanggal_hari_ini = now_wib.strftime("%Y-%m-%d")
    jam_sekarang = now_wib.strftime("%H:%M")

    conn = get_db()
    aktif_list = conn.execute("""
        SELECT t.id, t.produk_id, t.jumlah, t.created_at, p.batas_ambil
        FROM transaksi_booking t
        JOIN produk_surplus p ON t.produk_id = p.id
        WHERE t.status = 'MENUNGGU AMBIL'
    """).fetchall()

    for row in aktif_list:
        tgl_buat_wib = tanggal_hari_ini
        if row["created_at"]:
            try:
                dt_utc = datetime.strptime(row["created_at"], "%Y-%m-%d %H:%M:%S").replace(tzinfo=ZoneInfo("UTC"))
                tgl_buat_wib = dt_utc.astimezone(ZoneInfo("Asia/Jakarta")).strftime("%Y-%m-%d")
            except ValueError:
                pass

        if tgl_buat_wib < tanggal_hari_ini or (tgl_buat_wib == tanggal_hari_ini and jam_sekarang > row["batas_ambil"]):
            conn.execute("UPDATE transaksi_booking SET status = 'KEDALUWARSA' WHERE id = ?", (row["id"],))
            conn.execute("UPDATE produk_surplus SET stok = stok + ? WHERE id = ?", (row["jumlah"], row["produk_id"]))

    conn.commit()
    conn.close()

def login_required(role=None):
    def decorator(f):
        @wraps(f)
        def wrapper(*args, **kwargs):
            if "user_id" not in session:
                flash("Silakan login terlebih dahulu.", "warning")
                return redirect(url_for("login"))
            if role and session.get("role") != role:
                flash("Akses ditolak! Halaman tidak sesuai dengan jenis akun Anda.", "danger")
                if session.get("role") == "mitra":
                    return redirect(url_for("mitra_dashboard"))
                return redirect(url_for("index"))
            return f(*args, **kwargs)
        return wrapper
    return decorator

# --- AUTHENTICATION (USERNAME ONLY + APPROVAL MITRA) ---
@app.route("/register", methods=["GET", "POST"])
def register():
    if "user_id" in session:
        if session.get("role") == "mitra":
            return redirect(url_for("mitra_dashboard"))
        return redirect(url_for("index"))

    if request.method == "POST":
        username = request.form.get("username", "").strip().lower()
        nama_lengkap = request.form.get("nama_lengkap", "").strip()
        password = request.form.get("password", "")
        role = request.form.get("role", "pembeli")
        mitra_id = request.form.get("mitra_id") if role == "mitra" else None

        if not username or not nama_lengkap or len(password) < 4:
            flash("Lengkapi data dan pastikan password minimal 4 karakter.", "danger")
            return redirect(url_for("register"))

        if role not in ["pembeli", "mitra"]:
            role = "pembeli"

        if role == "mitra" and not mitra_id:
            flash("Akun Mitra wajib memilih toko terlebih dahulu.", "danger")
            return redirect(url_for("register"))

        status_akun = "PENDING" if role == "mitra" else "ACTIVE"

        conn = get_db()
        existing = conn.execute("SELECT id FROM users WHERE username = ?", (username,)).fetchone()
        if existing:
            conn.close()
            flash("Username sudah dipakai, silakan pilih username lain.", "danger")
            return redirect(url_for("register"))

        conn.execute(
            """INSERT INTO users (username, password_hash, nama_lengkap, role, mitra_id, status_akun)
               VALUES (?, ?, ?, ?, ?, ?)""",
            (username, generate_password_hash(password), nama_lengkap, role, mitra_id, status_akun)
        )
        conn.commit()
        conn.close()

        if status_akun == "PENDING":
            flash("Registrasi mitra berhasil! Akun Anda berstatus PENDING dan menunggu persetujuan admin.", "warning")
        else:
            flash("Registrasi berhasil! Silakan login menggunakan username Anda.", "success")
        return redirect(url_for("login"))

    conn = get_db()
    mitra_list = conn.execute("SELECT * FROM mitra").fetchall()
    conn.close()
    return render_template("register.html", mitra_list=mitra_list)

@app.route("/login", methods=["GET", "POST"])
def login():
    if "user_id" in session:
        if session.get("role") == "mitra":
            return redirect(url_for("mitra_dashboard"))
        return redirect(url_for("index"))

    if request.method == "POST":
        username = request.form.get("username", "").strip().lower()
        password = request.form.get("password", "")

        conn = get_db()
        user = conn.execute("SELECT * FROM users WHERE username = ?", (username,)).fetchone()
        conn.close()

        if user and check_password_hash(user["password_hash"], password):
            if user["status_akun"] != "ACTIVE":
                flash("Akun mitra Anda sedang menunggu persetujuan admin.", "warning")
                return redirect(url_for("login"))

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
    return redirect(url_for("login"))

# --- KATALOG, BOOKING & RIWAYAT PEMBELI ---
@app.route("/")
def index():
    if "user_id" not in session:
        return redirect(url_for("login"))
    if session.get("role") == "mitra":
        return redirect(url_for("mitra_dashboard"))

    cek_expired_booking()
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
@login_required(role="pembeli")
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
    cur = conn.cursor()
    produk = cur.execute("SELECT * FROM produk_surplus WHERE id = ?", (produk_id,)).fetchone()

    if not produk:
        conn.close()
        flash("Produk tidak ditemukan.", "danger")
        return redirect(url_for("index"))

    # Atomic Stock Update (mencegah race condition stok minus)
    cur.execute(
        "UPDATE produk_surplus SET stok = stok - ? WHERE id = ? AND stok >= ?",
        (jumlah, produk_id, jumlah)
    )
    if cur.rowcount == 0:
        conn.close()
        flash("Maaf, stok produk tidak mencukupi atau baru saja habis direbut pembeli lain!", "danger")
        return redirect(url_for("index"))

    total_bayar = produk["harga_diskon"] * jumlah
    kode = generate_kode_booking()

    cur.execute(
        """INSERT INTO transaksi_booking (kode_booking, produk_id, user_id, nama_pembeli, jumlah, total_bayar, status)
           VALUES (?, ?, ?, ?, ?, ?, 'MENUNGGU AMBIL')""",
        (kode, produk_id, session["user_id"], nama_pembeli, jumlah, total_bayar)
    )
    conn.commit()
    conn.close()

    return redirect(url_for("detail_booking", kode_booking=kode))

@app.route("/booking/<kode_booking>")
@login_required(role="pembeli")
def detail_booking(kode_booking):
    conn = get_db()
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

@app.route("/pesanan-saya")
@login_required(role="pembeli")
def pesanan_saya():
    cek_expired_booking()
    conn = get_db()
    riwayat = conn.execute("""
        SELECT t.*, p.nama_produk, p.batas_ambil, m.nama_toko, m.alamat
        FROM transaksi_booking t
        JOIN produk_surplus p ON t.produk_id = p.id
        JOIN mitra m ON p.mitra_id = m.id
        WHERE t.user_id = ?
        ORDER BY t.id DESC
    """, (session["user_id"],)).fetchall()
    conn.close()
    return render_template("pesanan_saya.html", riwayat=riwayat)

# --- DASHBOARD MITRA ---
@app.route("/mitra", methods=["GET", "POST"])
@login_required(role="mitra")
def mitra_dashboard():
    cek_expired_booking()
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

        # Validasi jam jual / batas ambil (20:00 - 21:30 WIB sesuai PRD)
        try:
            jam_ambil = datetime.strptime(batas_ambil, "%H:%M").time()
            jam_buka = datetime.strptime("20:00", "%H:%M").time()
            jam_tutup = datetime.strptime("21:30", "%H:%M").time()
            jam_valid = jam_buka <= jam_ambil <= jam_tutup
        except ValueError:
            jam_valid = False

        if not nama_produk or harga_normal < 1000 or not (50 <= diskon_persen <= 70) or stok < 1:
            conn.close()
            flash("Data produk tidak valid (diskon wajib 50-70%, harga minimal Rp1.000, stok minimal 1).", "danger")
            return redirect(url_for("mitra_dashboard"))

        if not jam_valid:
            conn.close()
            flash("Batas ambil harus berada di jam operasional flash sale (20:00 - 21:30 WIB).", "danger")
            return redirect(url_for("mitra_dashboard"))

        # Handle Upload Gambar Opsional (max 2 MB, jpg/jpeg/png/webp)
        nama_gambar = "default.jpg"
        file_gambar = request.files.get("gambar")
        if file_gambar and file_gambar.filename != "":
            if not allowed_file(file_gambar.filename):
                conn.close()
                flash("Format gambar harus JPG, JPEG, PNG, atau WEBP.", "danger")
                return redirect(url_for("mitra_dashboard"))

            aman = secure_filename(file_gambar.filename)
            ext = aman.rsplit(".", 1)[1].lower()
            nama_gambar = f"{uuid.uuid4().hex[:10]}.{ext}"
            file_gambar.save(os.path.join(UPLOAD_FOLDER, nama_gambar))

        harga_diskon = int(harga_normal * (100 - diskon_persen) / 100)

        conn.execute(
            """INSERT INTO produk_surplus 
               (mitra_id, nama_produk, harga_normal, diskon_persen, harga_diskon, stok, batas_ambil, gambar)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
            (mitra_id, nama_produk, harga_normal, diskon_persen, harga_diskon, stok, batas_ambil, nama_gambar)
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
    cek = conn.execute("""
        SELECT t.id, t.status FROM transaksi_booking t
        JOIN produk_surplus p ON t.produk_id = p.id
        WHERE t.kode_booking = ? AND p.mitra_id = ?
    """, (kode_booking, session["mitra_id"])).fetchone()

    if not cek:
        conn.close()
        flash("Pesanan tidak ditemukan untuk toko Anda.", "danger")
        return redirect(url_for("mitra_dashboard"))

    if cek["status"] != "MENUNGGU AMBIL":
        conn.close()
        flash(f"Pesanan {kode_booking} tidak dapat diverifikasi (status: {cek['status']}).", "warning")
        return redirect(url_for("mitra_dashboard"))

    conn.execute(
        "UPDATE transaksi_booking SET status = 'SELESAI DIAMBIL' WHERE kode_booking = ?",
        (kode_booking,)
    )
    conn.commit()
    conn.close()
    flash(f"Pesanan {kode_booking} berhasil diverifikasi selesai!", "success")
    return redirect(url_for("mitra_dashboard"))

if __name__ == "__main__":
    debug_mode = os.environ.get("FLASK_DEBUG", "1") == "1"
    app.run(debug=debug_mode)import os
    import uuid
    from datetime import datetime
    from zoneinfo import ZoneInfo
    from functools import wraps
    from flask import Flask, render_template, request, redirect, url_for, flash, session
    from flask_wtf.csrf import CSRFProtect
    from werkzeug.security import generate_password_hash, check_password_hash
    from werkzeug.utils import secure_filename
    from db import get_db, init_db, generate_kode_booking
    
    app = Flask(__name__)
    app.secret_key = os.environ.get("SECRET_KEY", "savebite-uty-growpath-v1-1-secret")
    app.config["SESSION_COOKIE_HTTPONLY"] = True
    app.config["SESSION_COOKIE_SAMESITE"] = "Lax"
    app.config["MAX_CONTENT_LENGTH"] = 2 * 1024 * 1024  # Batas upload maksimal 2 MB
    
    UPLOAD_FOLDER = os.path.join("static", "img")
    ALLOWED_EXTENSIONS = {"jpg", "jpeg", "png", "webp"}
    os.makedirs(UPLOAD_FOLDER, exist_ok=True)
    
    csrf = CSRFProtect(app)
    init_db()
    
    def allowed_file(filename):
        return "." in filename and filename.rsplit(".", 1)[1].lower() in ALLOWED_EXTENSIONS
    
    # Helper Auto-Expired Booking (berdasarkan waktu WIB / Asia/Jakarta)
    def cek_expired_booking():
        now_wib = datetime.now(ZoneInfo("Asia/Jakarta"))
        tanggal_hari_ini = now_wib.strftime("%Y-%m-%d")
        jam_sekarang = now_wib.strftime("%H:%M")
    
        conn = get_db()
        aktif_list = conn.execute("""
            SELECT t.id, t.produk_id, t.jumlah, t.created_at, p.batas_ambil
            FROM transaksi_booking t
            JOIN produk_surplus p ON t.produk_id = p.id
            WHERE t.status = 'MENUNGGU AMBIL'
        """).fetchall()
    
        for row in aktif_list:
            tgl_buat_wib = tanggal_hari_ini
            if row["created_at"]:
                try:
                    dt_utc = datetime.strptime(row["created_at"], "%Y-%m-%d %H:%M:%S").replace(tzinfo=ZoneInfo("UTC"))
                    tgl_buat_wib = dt_utc.astimezone(ZoneInfo("Asia/Jakarta")).strftime("%Y-%m-%d")
                except ValueError:
                    pass
    
            if tgl_buat_wib < tanggal_hari_ini or (tgl_buat_wib == tanggal_hari_ini and jam_sekarang > row["batas_ambil"]):
                conn.execute("UPDATE transaksi_booking SET status = 'KEDALUWARSA' WHERE id = ?", (row["id"],))
                conn.execute("UPDATE produk_surplus SET stok = stok + ? WHERE id = ?", (row["jumlah"], row["produk_id"]))
    
        conn.commit()
        conn.close()
    
    def login_required(role=None):
        def decorator(f):
            @wraps(f)
            def wrapper(*args, **kwargs):
                if "user_id" not in session:
                    flash("Silakan login terlebih dahulu.", "warning")
                    return redirect(url_for("login"))
                if role and session.get("role") != role:
                    flash("Akses ditolak! Halaman tidak sesuai dengan jenis akun Anda.", "danger")
                    if session.get("role") == "mitra":
                        return redirect(url_for("mitra_dashboard"))
                    return redirect(url_for("index"))
                return f(*args, **kwargs)
            return wrapper
        return decorator
    
    # --- AUTHENTICATION (USERNAME ONLY + APPROVAL MITRA) ---
    @app.route("/register", methods=["GET", "POST"])
    def register():
        if "user_id" in session:
            if session.get("role") == "mitra":
                return redirect(url_for("mitra_dashboard"))
            return redirect(url_for("index"))
    
        if request.method == "POST":
            username = request.form.get("username", "").strip().lower()
            nama_lengkap = request.form.get("nama_lengkap", "").strip()
            password = request.form.get("password", "")
            role = request.form.get("role", "pembeli")
            mitra_id = request.form.get("mitra_id") if role == "mitra" else None
    
            if not username or not nama_lengkap or len(password) < 4:
                flash("Lengkapi data dan pastikan password minimal 4 karakter.", "danger")
                return redirect(url_for("register"))
    
            if role not in ["pembeli", "mitra"]:
                role = "pembeli"
    
            if role == "mitra" and not mitra_id:
                flash("Akun Mitra wajib memilih toko terlebih dahulu.", "danger")
                return redirect(url_for("register"))
    
            status_akun = "PENDING" if role == "mitra" else "ACTIVE"
    
            conn = get_db()
            existing = conn.execute("SELECT id FROM users WHERE username = ?", (username,)).fetchone()
            if existing:
                conn.close()
                flash("Username sudah dipakai, silakan pilih username lain.", "danger")
                return redirect(url_for("register"))
    
            conn.execute(
                """INSERT INTO users (username, password_hash, nama_lengkap, role, mitra_id, status_akun)
                   VALUES (?, ?, ?, ?, ?, ?)""",
                (username, generate_password_hash(password), nama_lengkap, role, mitra_id, status_akun)
            )
            conn.commit()
            conn.close()
    
            if status_akun == "PENDING":
                flash("Registrasi mitra berhasil! Akun Anda berstatus PENDING dan menunggu persetujuan admin.", "warning")
            else:
                flash("Registrasi berhasil! Silakan login menggunakan username Anda.", "success")
            return redirect(url_for("login"))
    
        conn = get_db()
        mitra_list = conn.execute("SELECT * FROM mitra").fetchall()
        conn.close()
        return render_template("register.html", mitra_list=mitra_list)
    
    @app.route("/login", methods=["GET", "POST"])
    def login():
        if "user_id" in session:
            if session.get("role") == "mitra":
                return redirect(url_for("mitra_dashboard"))
            return redirect(url_for("index"))
    
        if request.method == "POST":
            username = request.form.get("username", "").strip().lower()
            password = request.form.get("password", "")
    
            conn = get_db()
            user = conn.execute("SELECT * FROM users WHERE username = ?", (username,)).fetchone()
            conn.close()
    
            if user and check_password_hash(user["password_hash"], password):
                if user["status_akun"] != "ACTIVE":
                    flash("Akun mitra Anda sedang menunggu persetujuan admin.", "warning")
                    return redirect(url_for("login"))
    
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
        return redirect(url_for("login"))
    
    # --- KATALOG, BOOKING & RIWAYAT PEMBELI ---
    @app.route("/")
    def index():
        if "user_id" not in session:
            return redirect(url_for("login"))
        if session.get("role") == "mitra":
            return redirect(url_for("mitra_dashboard"))
    
        cek_expired_booking()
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
    @login_required(role="pembeli")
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
        cur = conn.cursor()
        produk = cur.execute("SELECT * FROM produk_surplus WHERE id = ?", (produk_id,)).fetchone()
    
        if not produk:
            conn.close()
            flash("Produk tidak ditemukan.", "danger")
            return redirect(url_for("index"))
    
        # Atomic Stock Update (mencegah race condition stok minus)
        cur.execute(
            "UPDATE produk_surplus SET stok = stok - ? WHERE id = ? AND stok >= ?",
            (jumlah, produk_id, jumlah)
        )
        if cur.rowcount == 0:
            conn.close()
            flash("Maaf, stok produk tidak mencukupi atau baru saja habis direbut pembeli lain!", "danger")
            return redirect(url_for("index"))
    
        total_bayar = produk["harga_diskon"] * jumlah
        kode = generate_kode_booking()
    
        cur.execute(
            """INSERT INTO transaksi_booking (kode_booking, produk_id, user_id, nama_pembeli, jumlah, total_bayar, status)
               VALUES (?, ?, ?, ?, ?, ?, 'MENUNGGU AMBIL')""",
            (kode, produk_id, session["user_id"], nama_pembeli, jumlah, total_bayar)
        )
        conn.commit()
        conn.close()
    
        return redirect(url_for("detail_booking", kode_booking=kode))
    
    @app.route("/booking/<kode_booking>")
    @login_required(role="pembeli")
    def detail_booking(kode_booking):
        conn = get_db()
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
    
    @app.route("/pesanan-saya")
    @login_required(role="pembeli")
    def pesanan_saya():
        cek_expired_booking()
        conn = get_db()
        riwayat = conn.execute("""
            SELECT t.*, p.nama_produk, p.batas_ambil, m.nama_toko, m.alamat
            FROM transaksi_booking t
            JOIN produk_surplus p ON t.produk_id = p.id
            JOIN mitra m ON p.mitra_id = m.id
            WHERE t.user_id = ?
            ORDER BY t.id DESC
        """, (session["user_id"],)).fetchall()
        conn.close()
        return render_template("pesanan_saya.html", riwayat=riwayat)
    
    # --- DASHBOARD MITRA ---
    @app.route("/mitra", methods=["GET", "POST"])
    @login_required(role="mitra")
    def mitra_dashboard():
        cek_expired_booking()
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
    
            # Validasi jam jual / batas ambil (20:00 - 21:30 WIB sesuai PRD)
            try:
                jam_ambil = datetime.strptime(batas_ambil, "%H:%M").time()
                jam_buka = datetime.strptime("20:00", "%H:%M").time()
                jam_tutup = datetime.strptime("21:30", "%H:%M").time()
                jam_valid = jam_buka <= jam_ambil <= jam_tutup
            except ValueError:
                jam_valid = False
    
            if not nama_produk or harga_normal < 1000 or not (50 <= diskon_persen <= 70) or stok < 1:
                conn.close()
                flash("Data produk tidak valid (diskon wajib 50-70%, harga minimal Rp1.000, stok minimal 1).", "danger")
                return redirect(url_for("mitra_dashboard"))
    
            if not jam_valid:
                conn.close()
                flash("Batas ambil harus berada di jam operasional flash sale (20:00 - 21:30 WIB).", "danger")
                return redirect(url_for("mitra_dashboard"))
    
            # Handle Upload Gambar Opsional (max 2 MB, jpg/jpeg/png/webp)
            nama_gambar = "default.jpg"
            file_gambar = request.files.get("gambar")
            if file_gambar and file_gambar.filename != "":
                if not allowed_file(file_gambar.filename):
                    conn.close()
                    flash("Format gambar harus JPG, JPEG, PNG, atau WEBP.", "danger")
                    return redirect(url_for("mitra_dashboard"))
    
                aman = secure_filename(file_gambar.filename)
                ext = aman.rsplit(".", 1)[1].lower()
                nama_gambar = f"{uuid.uuid4().hex[:10]}.{ext}"
                file_gambar.save(os.path.join(UPLOAD_FOLDER, nama_gambar))
    
            harga_diskon = int(harga_normal * (100 - diskon_persen) / 100)
    
            conn.execute(
                """INSERT INTO produk_surplus 
                   (mitra_id, nama_produk, harga_normal, diskon_persen, harga_diskon, stok, batas_ambil, gambar)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
                (mitra_id, nama_produk, harga_normal, diskon_persen, harga_diskon, stok, batas_ambil, nama_gambar)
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
        cek = conn.execute("""
            SELECT t.id, t.status FROM transaksi_booking t
            JOIN produk_surplus p ON t.produk_id = p.id
            WHERE t.kode_booking = ? AND p.mitra_id = ?
        """, (kode_booking, session["mitra_id"])).fetchone()
    
        if not cek:
            conn.close()
            flash("Pesanan tidak ditemukan untuk toko Anda.", "danger")
            return redirect(url_for("mitra_dashboard"))
    
        if cek["status"] != "MENUNGGU AMBIL":
            conn.close()
            flash(f"Pesanan {kode_booking} tidak dapat diverifikasi (status: {cek['status']}).", "warning")
            return redirect(url_for("mitra_dashboard"))
    
        conn.execute(
            "UPDATE transaksi_booking SET status = 'SELESAI DIAMBIL' WHERE kode_booking = ?",
            (kode_booking,)
        )
        conn.commit()
        conn.close()
        flash(f"Pesanan {kode_booking} berhasil diverifikasi selesai!", "success")
        return redirect(url_for("mitra_dashboard"))
    
    if __name__ == "__main__":
        debug_mode = os.environ.get("FLASK_DEBUG", "1") == "1"
        app.run(debug=debug_mode)
