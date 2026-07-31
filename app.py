from flask import Flask, render_template, request, redirect, url_for, session, flash
from werkzeug.security import generate_password_hash, check_password_hash
from datetime import datetime
import sqlite3

from database import create_tables, connect_db

app = Flask(__name__)
app.secret_key = "your_secret_key_change_this"

create_tables()


def create_default_users():
    conn = connect_db()
    cursor = conn.cursor()

    cursor.execute("SELECT * FROM users WHERE username = ?", ("admin",))
    if not cursor.fetchone():
        cursor.execute(
            "INSERT INTO users (username, password, role) VALUES (?, ?, ?)",
            ("admin", generate_password_hash("admin123"), "admin")
        )

    cursor.execute("SELECT * FROM users WHERE username = ?", ("john",))
    if not cursor.fetchone():
        cursor.execute(
            "INSERT INTO users (username, password, role) VALUES (?, ?, ?)",
            ("john", generate_password_hash("user123"), "user")
        )

    conn.commit()
    conn.close()


create_default_users()


@app.route("/")
def home():
    return render_template("login.html")


@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "").strip()

        conn = connect_db()
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM users WHERE username = ?", (username,))
        user = cursor.fetchone()
        conn.close()

        if user and check_password_hash(user[2], password):
            session["username"] = user[1]
            session["role"] = user[3]
            session["user_id"] = user[0]

            if user[3] == "admin":
                return redirect(url_for("admin_dashboard"))
            return redirect(url_for("user_dashboard"))

        flash("Invalid username or password")

    return render_template("login.html")


@app.route("/admin")
def admin_dashboard():
    if session.get("role") != "admin":
        return redirect(url_for("login"))

    conn = connect_db()
    cursor = conn.cursor()

    cursor.execute("""
        SELECT id, username, role
        FROM users
        ORDER BY id DESC
    """)
    users = cursor.fetchall()

    selected_user_id = request.args.get("user_id", type=int)

    if selected_user_id is None and users:
        selected_user_id = users[0][0]

    selected_user = None
    records = []

    if selected_user_id:
        cursor.execute("""
            SELECT id, username, role
            FROM users
            WHERE id = ?
        """, (selected_user_id,))
        selected_user = cursor.fetchone()

        if selected_user:
            cursor.execute("""
                SELECT date, in_time, out_time, total_hours
                FROM attendance
                WHERE user_id = ?
                ORDER BY date DESC, id DESC
            """, (selected_user_id,))
            records = cursor.fetchall()

    conn.close()

    return render_template(
        "admin.html",
        users=users,
        selected_user=selected_user,
        selected_user_id=selected_user_id,
        records=records
    )


@app.route("/admin/settings", methods=["GET", "POST"])
def admin_settings():
    if session.get("role") != "admin":
        return redirect(url_for("login"))

    if request.method == "POST":
        new_username = request.form.get("username", "").strip()
        new_password = request.form.get("password", "").strip()

        if not new_username or not new_password:
            flash("Username and password are required")
            return redirect(url_for("admin_settings"))

        conn = connect_db()
        cursor = conn.cursor()

        try:
            cursor.execute(
                "SELECT id FROM users WHERE username = ? AND id != ?",
                (new_username, session["user_id"])
            )
            existing = cursor.fetchone()

            if existing:
                flash("Username already exists")
                conn.close()
                return redirect(url_for("admin_settings"))

            cursor.execute("""
                UPDATE users
                SET username = ?, password = ?
                WHERE id = ? AND role = 'admin'
            """, (new_username, generate_password_hash(new_password), session["user_id"]))

            conn.commit()
            conn.close()

            session["username"] = new_username
            flash("Admin credentials updated successfully")
            return redirect(url_for("admin_dashboard"))

        except sqlite3.IntegrityError:
            conn.close()
            flash("Username already exists")
            return redirect(url_for("admin_settings"))

    return render_template("admin_settings.html")


@app.route("/create_user", methods=["GET", "POST"])
def create_user():
    if session.get("role") != "admin":
        return redirect(url_for("login"))

    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "").strip()

        if not username or not password:
            flash("Username and password are required")
            return redirect(url_for("create_user"))

        conn = connect_db()
        cursor = conn.cursor()

        try:
            cursor.execute(
                "INSERT INTO users (username, password, role) VALUES (?, ?, ?)",
                (username, generate_password_hash(password), "user")
            )
            conn.commit()
            flash("User created successfully")
        except sqlite3.IntegrityError:
            flash("User already exists")
        finally:
            conn.close()

        return redirect(url_for("create_user"))

    return render_template("create_user.html")


@app.route("/user")
def user_dashboard():
    if session.get("role") != "user":
        return redirect(url_for("login"))

    conn = connect_db()
    cursor = conn.cursor()

    cursor.execute("""
        SELECT date, in_time, out_time, total_hours
        FROM attendance
        WHERE user_id = ?
        ORDER BY date DESC, id DESC
    """, (session["user_id"],))
    records = cursor.fetchall()

    conn.close()

    return render_template(
        "user.html",
        username=session.get("username"),
        records=records
    )


@app.route("/in_time", methods=["POST"])
def in_time():
    if "user_id" not in session:
        return redirect(url_for("login"))

    conn = connect_db()
    cursor = conn.cursor()

    now = datetime.now()
    date = now.strftime("%Y-%m-%d")
    time = now.strftime("%H:%M:%S")

    cursor.execute("""
        SELECT id, in_time, out_time
        FROM attendance
        WHERE user_id = ? AND date = ?
    """, (session["user_id"], date))
    record = cursor.fetchone()

    if record is None:
        cursor.execute("""
            INSERT INTO attendance (user_id, date, in_time)
            VALUES (?, ?, ?)
        """, (session["user_id"], date, time))
        conn.commit()
        flash("In-Time marked successfully")
    else:
        if record[1]:
            flash("In-Time already marked for today")
        else:
            cursor.execute("""
                UPDATE attendance
                SET in_time = ?
                WHERE id = ?
            """, (time, record[0]))
            conn.commit()
            flash("In-Time marked successfully")

    conn.close()
    return redirect(url_for("user_dashboard"))


@app.route("/out_time", methods=["POST"])
def out_time():
    if "user_id" not in session:
        return redirect(url_for("login"))

    conn = connect_db()
    cursor = conn.cursor()

    now = datetime.now()
    date = now.strftime("%Y-%m-%d")
    out_time_str = now.strftime("%H:%M:%S")

    cursor.execute("""
        SELECT id, in_time, out_time
        FROM attendance
        WHERE user_id = ? AND date = ?
    """, (session["user_id"], date))
    record = cursor.fetchone()

    if record is None:
        flash("Please mark In-Time first")
    else:
        attendance_id, in_time_value, existing_out_time = record

        if not in_time_value:
            flash("Please mark In-Time first")
        elif existing_out_time:
            flash("Out-Time already marked for today")
        else:
            in_dt = datetime.strptime(f"{date} {in_time_value}", "%Y-%m-%d %H:%M:%S")
            out_dt = datetime.strptime(f"{date} {out_time_str}", "%Y-%m-%d %H:%M:%S")
            total_hours = round((out_dt - in_dt).total_seconds() / 3600, 2)

            cursor.execute("""
                UPDATE attendance
                SET out_time = ?, total_hours = ?
                WHERE id = ?
            """, (out_time_str, total_hours, attendance_id))
            conn.commit()
            flash("Out-Time marked successfully")

    conn.close()
    return redirect(url_for("user_dashboard"))


@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("login"))


if __name__ == "__main__":
    app.run(debug=True)