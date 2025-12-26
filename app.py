from flask import Flask, render_template, request, redirect, url_for, session, flash
import sqlite3
from datetime import datetime, date
import random

app = Flask(__name__)
app.secret_key = "super-secret-key-change-me"

DB_NAME = "app.db"


# -------------------- DB --------------------
def get_db():
    conn = sqlite3.connect(DB_NAME)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    conn = get_db()
    cur = conn.cursor()

    cur.execute("""
    CREATE TABLE IF NOT EXISTS users (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        school_no TEXT UNIQUE NOT NULL,
        password TEXT NOT NULL,
        full_name TEXT NOT NULL,
        gender TEXT DEFAULT 'Erkek',
        birth_date TEXT DEFAULT '',
        age INTEGER DEFAULT 0,
        height_cm REAL DEFAULT 0,
        weight_kg REAL DEFAULT 0,
        diet TEXT DEFAULT 'Normal',
        allergy TEXT DEFAULT 'Yok',
        balance REAL DEFAULT 0
    )
    """)

    cur.execute("""
    CREATE TABLE IF NOT EXISTS reservations (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL,
        day TEXT NOT NULL,
        main TEXT NOT NULL,
        soup TEXT NOT NULL,
        side TEXT NOT NULL,
        price REAL NOT NULL,
        created_at TEXT NOT NULL,
        UNIQUE(user_id, day),
        FOREIGN KEY(user_id) REFERENCES users(id)
    )
    """)

    conn.commit()
    conn.close()


init_db()


# -------------------- Helpers --------------------
def calculate_age(birth_str: str) -> int:
    if not birth_str:
        return 0
    try:
        y, m, d = map(int, birth_str.split("-"))  # yyyy-mm-dd
        b = date(y, m, d)
        today = date.today()
        age = today.year - b.year - ((today.month, today.day) < (b.month, b.day))
        return max(age, 0)
    except:
        return 0


def current_user():
    uid = session.get("user_id")
    if not uid:
        return None
    conn = get_db()
    user = conn.execute("SELECT * FROM users WHERE id=?", (uid,)).fetchone()
    conn.close()
    return user


@app.context_processor
def inject_globals():
    return {
        "session_user": current_user()
    }


def login_required():
    if not session.get("user_id"):
        return False
    return True


# -------------------- Weekly Menu --------------------
DAYS = ["Pazartesi", "Salı", "Çarşamba", "Perşembe", "Cuma"]
PRICE = 50.0

MAINS = ["Bulgur Pilavı", "İzmir Köfte", "Tavuk Döner", "Peynirli Makarna", "Kuru Fasulye", "Et Sote", "Tavuk Sote"]
SOUPS = ["Köylü Çorba", "Sebze Çorba", "Yüksük Çorba", "Ezogelin Çorba", "Tarhana Çorba", "Mercimek Çorbası"]
SIDES = ["Coleslaw Salata", "Ayran", "Kuskus", "Haydari", "Yoğurt", "Mevsim Salata", "İrmik Helvası", "Sütlaç", "Islak Kek"]

def build_weekly_menu():
    random.seed(42)  # her çalıştırmada sabit bir menü istersen kalsın, istemezsen kaldır
    weekly = {}
    for d in DAYS:
        weekly[d] = {
            "day": d,
            "main": random.choice(MAINS),
            "soup": random.choice(SOUPS),
            "side": random.choice(SIDES),
            "price": PRICE
        }
    return weekly


# -------------------- Routes --------------------
@app.route("/", methods=["GET", "POST"])
def home():
    # Üst bardaki mini login formu buraya POST eder
    if request.method == "POST":
        school_no = request.form.get("school_no", "").strip()
        password = request.form.get("password", "").strip()

        if not school_no or not password:
            return render_template("login.html", title="Giriş", error="Okul No ve şifre gerekli.")

        conn = get_db()
        user = conn.execute(
            "SELECT * FROM users WHERE school_no=? AND password=?",
            (school_no, password)
        ).fetchone()
        conn.close()

        if not user:
            return render_template("login.html", title="Giriş", error="Okul numarası veya şifre hatalı.")

        session["user_id"] = user["id"]
        session["cart"] = []  # sepet sıfırlansın
        return redirect(url_for("dashboard"))

    return render_template("login.html", title="Giriş", error=None)


@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("home"))


@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        full_name = request.form.get("full_name", "").strip()
        school_no = request.form.get("school_no", "").strip()
        password = request.form.get("password", "").strip()
        password2 = request.form.get("password2", "").strip()
        gender = request.form.get("gender", "Erkek")
        birth_date = request.form.get("birth_date", "").strip()
        height_cm = request.form.get("height_cm", "0").strip()
        weight_kg = request.form.get("weight_kg", "0").strip()
        diet = request.form.get("diet", "Normal")
        allergy = request.form.get("allergy", "Yok")

        if not all([full_name, school_no, password, password2]):
            return render_template("register.html", title="Kayıt Ol", error="Lütfen zorunlu alanları doldurun.")

        if password != password2:
            return render_template("register.html", title="Kayıt Ol", error="Şifreler uyuşmuyor.")

        age = calculate_age(birth_date)

        try:
            height_cm = float(str(height_cm).replace(",", "."))
        except:
            height_cm = 0.0
        try:
            weight_kg = float(str(weight_kg).replace(",", "."))
        except:
            weight_kg = 0.0

        conn = get_db()
        try:
            conn.execute("""
                INSERT INTO users (school_no, password, full_name, gender, birth_date, age, height_cm, weight_kg, diet, allergy, balance)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (school_no, password, full_name, gender, birth_date, age, height_cm, weight_kg, diet, allergy, 999.0))

            conn.commit()
        except sqlite3.IntegrityError:
            conn.close()
            return render_template("register.html", title="Kayıt Ol", error="Bu okul numarası zaten kayıtlı.")
        conn.close()

        return redirect(url_for("home"))

    return render_template("register.html", title="Kayıt Ol", error=None)


@app.route("/dashboard")
def dashboard():
    if not login_required():
        return redirect(url_for("home"))
    return render_template("dashboard.html", title="Ana Sayfa")


@app.route("/ayarlar")
def ayarlar():
    if not login_required():
        return redirect(url_for("home"))
    return render_template("ayarlar.html", title="Ayarlar")


@app.route("/sepet", methods=["GET", "POST"])
def sepet():
    if not login_required():
        return redirect(url_for("home"))

    # Sepeti boşalt
    if request.method == "POST" and request.form.get("action") == "clear":
        session["cart"] = []
        return redirect(url_for("sepet"))

    cart = session.get("cart", [])
    total = sum(float(i.get("price", 0)) for i in cart) if isinstance(cart, list) else 0
    return render_template("sepet.html", title="Sepet", cart=cart, total=total)


@app.route("/haftalik-menu")
def haftalik_menu():
    if not login_required():
        return redirect(url_for("home"))
    weekly = build_weekly_menu()
    return render_template("haftalik_menu.html", title="Haftalık Menü", weekly=weekly)


@app.route("/rezervasyon", methods=["GET", "POST"])
def rezervasyon():
    if not login_required():
        return redirect(url_for("home"))

    weekly = build_weekly_menu()
    uid = session["user_id"]

    conn = get_db()
    taken = conn.execute("SELECT day FROM reservations WHERE user_id=?", (uid,)).fetchall()
    conn.close()
    taken_days = {r["day"] for r in taken}

    if request.method == "POST":
        action = request.form.get("action")
        day = request.form.get("day")

        if day not in DAYS:
            return redirect(url_for("rezervasyon"))

        if action == "add_to_cart":
            # Sepete ekle
            cart = session.get("cart", [])
            item = weekly[day].copy()
            cart.append(item)
            session["cart"] = cart
            flash(f"{day} sepete eklendi.", "ok")
            return redirect(url_for("rezervasyon"))

        if action == "buy":
            # Satın al (rezervasyon oluştur) -> bakiye düş
            conn = get_db()
            user = conn.execute("SELECT * FROM users WHERE id=?", (uid,)).fetchone()

            if day in taken_days:
                conn.close()
                flash(f"{day} zaten alınmış.", "err")
                return redirect(url_for("rezervasyon"))

            if float(user["balance"]) < PRICE:
                conn.close()
                flash("Yetersiz bakiye. Önce bakiye yükleyin.", "err")
                return redirect(url_for("bakiye_yukle"))

            item = weekly[day]
            try:
                conn.execute("""
                    INSERT INTO reservations (user_id, day, main, soup, side, price, created_at)
                    VALUES (?, ?, ?, ?, ?, ?, ?)
                """, (uid, item["day"], item["main"], item["soup"], item["side"], item["price"], datetime.now().isoformat(timespec="seconds")))
                conn.execute("UPDATE users SET balance=balance-? WHERE id=?", (PRICE, uid))
                conn.commit()
                flash(f"{day} rezervasyonu yapıldı ✅", "ok")
            except sqlite3.IntegrityError:
                flash(f"{day} zaten alınmış.", "err")
            conn.close()
            return redirect(url_for("rezervasyon"))

    return render_template("rezervasyon.html", title="Rezervasyon Yap", weekly=weekly, taken_days=taken_days, price=PRICE)


@app.route("/rezervasyonlarim")
def rezervasyonlarim():
    if not login_required():
        return redirect(url_for("home"))
    uid = session["user_id"]
    conn = get_db()
    rows = conn.execute("""
        SELECT day, main, soup, side, price, created_at
        FROM reservations
        WHERE user_id=?
        ORDER BY created_at DESC
    """, (uid,)).fetchall()
    conn.close()
    return render_template("rezervasyonlarim.html", title="Rezervasyonlarım", rows=rows)


@app.route("/bakiye-yukle", methods=["GET", "POST"])
def bakiye_yukle():
    if not login_required():
        return redirect(url_for("home"))

    uid = session["user_id"]
    conn = get_db()
    user = conn.execute("SELECT * FROM users WHERE id=?", (uid,)).fetchone()
    conn.close()

    # Bu sayfa artık "bakiye ekleme" değil, ödeme bilgisi demo ekranı.
    # Kart bilgileri DB'ye kaydedilmeyecek.
    if request.method == "POST":
        cc_number = request.form.get("cc_number", "").strip()
        cc_month = request.form.get("cc_month", "").strip()
        cc_year = request.form.get("cc_year", "").strip()
        cc_cvv = request.form.get("cc_cvv", "").strip()

        # Basit doğrulama (demo)
        if not (cc_number and cc_month and cc_year and cc_cvv):
            return render_template(
                "bakiye_yukle.html",
                title="Bakiye Yükle",
                user=user,
                error="Lütfen kart numarası, ay, yıl ve CVV alanlarını doldurun.",
                success=None
            )

        if len(cc_cvv) != 3 or not cc_cvv.isdigit():
            return render_template(
                "bakiye_yukle.html",
                title="Bakiye Yükle",
                user=user,
                error="CVV 3 haneli olmalı.",
                success=None
            )

        return render_template(
            "bakiye_yukle.html",
            title="Bakiye Yükle",
            user=user,
            error=None,
            success="Ödeme bilgisi alındı ✅ (Demo)"
        )

    return render_template("bakiye_yukle.html", title="Bakiye Yükle", user=user, error=None, success=None)



@app.route("/kisisel-bilgilerim", methods=["GET", "POST"])
def kisisel_bilgilerim():
    if not login_required():
        return redirect(url_for("home"))

    uid = session["user_id"]
    conn = get_db()
    user = conn.execute("SELECT * FROM users WHERE id=?", (uid,)).fetchone()

    if request.method == "POST":
        full_name = request.form.get("full_name", "").strip()
        birth_date = request.form.get("birth_date", "").strip()
        height_cm = request.form.get("height_cm", "0").strip()
        weight_kg = request.form.get("weight_kg", "0").strip()
        diet = request.form.get("diet", "Normal")
        allergy = request.form.get("allergy", "Yok")

        age = calculate_age(birth_date)

        try:
            height_cm = float(str(height_cm).replace(",", "."))
        except:
            height_cm = float(user["height_cm"] or 0)
        try:
            weight_kg = float(str(weight_kg).replace(",", "."))
        except:
            weight_kg = float(user["weight_kg"] or 0)

        conn.execute("""
            UPDATE users
            SET full_name=?, birth_date=?, age=?, height_cm=?, weight_kg=?, diet=?, allergy=?
            WHERE id=?
        """, (full_name or user["full_name"], birth_date, age, height_cm, weight_kg, diet, allergy, uid))
        conn.commit()
        user = conn.execute("SELECT * FROM users WHERE id=?", (uid,)).fetchone()
        conn.close()
        return render_template("kisisel_bilgilerim.html", title="Kişisel Bilgilerim", user=user, success="Güncellendi ✅")

    conn.close()
    return render_template("kisisel_bilgilerim.html", title="Kişisel Bilgilerim", user=user)


@app.route("/kalori", methods=["GET", "POST"])
def kalori():
    if not login_required():
        return redirect(url_for("home"))

    user = current_user()
    # Eksik alanlar için güvenli get
    age = int(user["age"] or 0)
    height = float(user["height_cm"] or 0)
    weight = float(user["weight_kg"] or 0)
    gender = (user["gender"] or "Erkek")

    result = None

    if request.method == "POST":
        activity = request.form.get("activity", "sedentary")
        goal = request.form.get("goal", "maintain")

        # Basit BMR (Mifflin-St Jeor)
        if gender.lower().startswith("k"):
            bmr = 10 * weight + 6.25 * height - 5 * age - 161
        else:
            bmr = 10 * weight + 6.25 * height - 5 * age + 5

        mult = {
            "sedentary": 1.2,
            "light": 1.375,
            "moderate": 1.55,
            "active": 1.725,
            "very": 1.9
        }.get(activity, 1.2)

        tdee = bmr * mult

        if goal == "lose":
            target = tdee - 400
        elif goal == "gain":
            target = tdee + 350
        else:
            target = tdee

        # basit makro: protein 1.8g/kg, yağ 0.9g/kg, kalanı karbonhidrat
        protein_g = 1.8 * weight
        fat_g = 0.9 * weight
        calories_pf = protein_g * 4 + fat_g * 9
        carbs_g = max((target - calories_pf) / 4, 0)

        result = {
            "bmr": round(bmr, 0),
            "tdee": round(tdee, 0),
            "target": round(target, 0),
            "protein_g": round(protein_g, 0),
            "fat_g": round(fat_g, 0),
            "carbs_g": round(carbs_g, 0)
        }

    return render_template("kalori.html", title="Kalori Hesaplayıcı", user=user, result=result)


if __name__ == "__main__":
    app.run(debug=True)
