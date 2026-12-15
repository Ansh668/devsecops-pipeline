import os
import sqlite3
import subprocess
import tempfile
from datetime import datetime
from functools import wraps
from flask import Flask, render_template, request, jsonify, session, redirect, url_for
from werkzeug.security import generate_password_hash, check_password_hash
from prometheus_flask_exporter import PrometheusMetrics

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", "devsecops-super-secret-key")
metrics = PrometheusMetrics(app)

DB_DIR = os.environ.get("DB_DIR", os.path.join(os.path.dirname(__file__), "..", "data"))
DB_PATH = os.path.join(DB_DIR, "devsecops.db")

def get_db():
    os.makedirs(DB_DIR, exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    with get_db() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT UNIQUE NOT NULL,
                password TEXT NOT NULL,
                role TEXT NOT NULL
            )
        """)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS audit_logs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                timestamp TEXT NOT NULL,
                user TEXT NOT NULL,
                action TEXT NOT NULL,
                status TEXT NOT NULL
            )
        """)
        conn.execute(
            "INSERT OR IGNORE INTO users (username, password, role) VALUES (?, ?, ?)",
            ("admin", generate_password_hash("admin123"), "admin")
        )
        conn.commit()

init_db()

def log_event(username, action, status):
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    with get_db() as conn:
        conn.execute(
            "INSERT INTO audit_logs (timestamp, user, action, status) VALUES (?, ?, ?, ?)",
            (timestamp, username, action, status)
        )
        conn.commit()

def login_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if "username" not in session:
            return redirect(url_for("login"))
        return f(*args, **kwargs)
    return decorated

def admin_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if session.get("role") != "admin":
            return jsonify({"error": "Administrator privileges required."}), 403
        return f(*args, **kwargs)
    return decorated

@app.route("/")
def landing():
    if "username" in session:
        return redirect(url_for("dashboard"))
    return render_template("welcome.html")

@app.route("/login", methods=["GET", "POST"])
def login():
    error = None
    portal = request.args.get("portal", "user")
    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")

        with get_db() as conn:
            user_record = conn.execute(
                "SELECT * FROM users WHERE username = ?", (username,)
            ).fetchone()

        if user_record and check_password_hash(user_record["password"], password):
            session["username"] = user_record["username"]
            session["role"] = user_record["role"]
            log_event(username, f"{user_record['role'].upper()} Login", "SUCCESS")
            return redirect(url_for("dashboard"))
        else:
            log_event(username or "unknown", "Failed Login Attempt", "BLOCKED")
            error = "Invalid username or password."

    return render_template("login.html", error=error, mode="login", portal=portal)

@app.route("/register", methods=["GET", "POST"])
def register():
    error = None
    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")
        confirm_password = request.form.get("confirm_password", "")

        if len(username) < 3:
            error = "Username must be at least 3 characters long."
        elif username.lower() == "admin":
            error = "The username 'admin' is reserved for the system administrator."
        elif len(password) < 4:
            error = "Password must be at least 4 characters long."
        elif password != confirm_password:
            error = "Passwords do not match."
        else:
            try:
                with get_db() as conn:
                    conn.execute(
                        "INSERT INTO users (username, password, role) VALUES (?, ?, ?)",
                        (username, generate_password_hash(password), "user")
                    )
                    conn.commit()
                session["username"] = username
                session["role"] = "user"
                log_event(username, "New User Registration", "CREATED")
                return redirect(url_for("dashboard"))
            except sqlite3.IntegrityError:
                error = "Username already exists. Please choose another."

    return render_template("login.html", error=error, mode="register", portal="user")

@app.route("/logout")
def logout():
    user = session.pop("username", None)
    session.pop("role", None)
    if user:
        log_event(user, "User Logout", "INFO")
    return redirect(url_for("landing"))

@app.route("/dashboard")
@login_required
def dashboard():
    logs = []
    if session["role"] == "admin":
        with get_db() as conn:
            logs = conn.execute(
                "SELECT timestamp, user, action, status FROM audit_logs ORDER BY id DESC LIMIT 100"
            ).fetchall()

    return render_template(
        "index.html",
        username=session["username"],
        role=session["role"],
        logs=logs
    )

@app.route("/health")
def health():
    return jsonify({"status": "healthy", "database": "sqlite", "version": "2.0.0"}), 200

@app.route("/api/validate", methods=["POST"])
@login_required
def validate_snippet():
    data = request.get_json() or {}
    code = data.get("code", "")
    username = session["username"]

    if "eval(" in code or "exec(" in code:
        log_event(username, "Static Security Check", "BLOCKED (Unsafe Execution)")
        return jsonify({"secure": False, "issue": "Unsafe dynamic execution detected."}), 400

    log_event(username, "Static Security Check", "PASSED")
    return jsonify({"secure": True, "message": "Code passed basic security check."}), 200

@app.route("/api/run-pytest", methods=["POST"])
@login_required
def run_pytest():
    data = request.get_json() or {}
    source_code = data.get("code", "")
    test_code = data.get("test_code", "")
    username = session["username"]

    if not test_code.strip():
        return jsonify({"passed": False, "output": "Please enter at least one pytest function."}), 400

    with tempfile.TemporaryDirectory() as tmpdir:
        src_path = os.path.join(tmpdir, "user_code.py")
        test_path = os.path.join(tmpdir, "test_user_code.py")

        with open(src_path, "w", encoding="utf-8") as f:
            f.write(source_code)

        with open(test_path, "w", encoding="utf-8") as f:
            f.write("from user_code import *\n\n" + test_code)

        try:
            result = subprocess.run(
                ["pytest", test_path, "-v", "--tb=short"],
                cwd=tmpdir,
                capture_output=True,
                text=True,
                timeout=5
            )
            output = (result.stdout + "\n" + result.stderr).strip()
            passed = result.returncode == 0
            log_event(username, "Interactive Pytest Execution", "PASSED" if passed else "FAILED")
            return jsonify({"passed": passed, "output": output}), 200
        except subprocess.TimeoutExpired:
            log_event(username, "Interactive Pytest Execution", "TIMEOUT")
            return jsonify({
                "passed": False,
                "output": "Execution timed out (5-second limit exceeded)."
            }), 408

@app.route("/api/admin/clear-logs", methods=["POST"])
@login_required
@admin_required
def clear_logs():
    with get_db() as conn:
        conn.execute("DELETE FROM audit_logs")
        conn.commit()
    log_event(session["username"], "Cleared Audit Logs", "ADMIN_ACTION")
    return jsonify({"message": "Audit logs cleared."}), 200

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000)
