"""
Subscription Tracker - Flask App
Run: python app.py
Then open: http://127.0.0.1:5000
"""
import json
import os
from datetime import datetime, date
from functools import wraps
from flask import (
    Flask, render_template, request, redirect, url_for, session, flash, jsonify
)
from werkzeug.security import generate_password_hash, check_password_hash

app = Flask(__name__)
app.secret_key = "change-this-secret-key-in-production"

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
SUBS_FILE = os.path.join(BASE_DIR, "subscriptions.json")
USERS_FILE = os.path.join(BASE_DIR, "users.json")


# ---------- JSON helpers ----------
def load_json(path, default):
    if not os.path.exists(path):
        with open(path, "w") as f:
            json.dump(default, f, indent=2)
        return default
    with open(path, "r") as f:
        try:
            return json.load(f)
        except json.JSONDecodeError:
            return default


def save_json(path, data):
    with open(path, "w") as f:
        json.dump(data, f, indent=2, default=str)


def init_files():
    # Seed default admin if users file is empty
    users = load_json(USERS_FILE, {"users": []})
    if not users["users"]:
        users["users"].append({
            "id": 1,
            "username": "admin",
            "email": "admin@example.com",
            "password": generate_password_hash("admin123"),
            "role": "admin",
        })
        save_json(USERS_FILE, users)
    load_json(SUBS_FILE, {"subscriptions": []})


# ---------- Subscription logic ----------
def enrich_subscription(sub):
    """Compute days_left and alert status for a subscription."""
    try:
        renewal = datetime.strptime(sub["renewal_date"], "%Y-%m-%d").date()
    except Exception:
        sub["days_left"] = None
        sub["alert"] = "Unknown"
        return sub
    today = date.today()
    diff = (renewal - today).days
    sub["days_left"] = diff
    if diff < 0:
        sub["alert"] = "Expired"
    elif diff <= 7:
        sub["alert"] = "Upcoming"
    else:
        sub["alert"] = "Active"
    return sub


# ---------- Auth helpers ----------
def login_required(f):
    @wraps(f)
    def wrapper(*args, **kwargs):
        if "user_id" not in session:
            flash("Please log in first.", "error")
            return redirect(url_for("login"))
        return f(*args, **kwargs)
    return wrapper


def admin_required(f):
    @wraps(f)
    def wrapper(*args, **kwargs):
        if session.get("role") != "admin":
            flash("Admin access only.", "error")
            return redirect(url_for("dashboard"))
        return f(*args, **kwargs)
    return wrapper


def get_user_by_email(email):
    users = load_json(USERS_FILE, {"users": []})["users"]
    for u in users:
        if u["email"].lower() == email.lower():
            return u
    return None


# ---------- Routes ----------
@app.route("/")
def home():
    if "user_id" in session:
        return redirect(url_for("dashboard"))
    return redirect(url_for("login"))


@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        username = request.form.get("username", "").strip()
        email = request.form.get("email", "").strip()
        password = request.form.get("password", "")
        role = request.form.get("role", "user")
        if not username or not email or not password:
            flash("All fields are required.", "error")
            return redirect(url_for("register"))
        if get_user_by_email(email):
            flash("Email already registered.", "error")
            return redirect(url_for("register"))
        data = load_json(USERS_FILE, {"users": []})
        new_id = (max([u["id"] for u in data["users"]], default=0)) + 1
        data["users"].append({
            "id": new_id,
            "username": username,
            "email": email,
            "password": generate_password_hash(password),
            "role": role if role in ("user", "admin") else "user",
        })
        save_json(USERS_FILE, data)
        flash("Account created! Please log in.", "success")
        return redirect(url_for("login"))
    return render_template("register.html")


@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        email = request.form.get("email", "").strip()
        password = request.form.get("password", "")
        user = get_user_by_email(email)
        if not user or not check_password_hash(user["password"], password):
            flash("Invalid email or password.", "error")
            return redirect(url_for("login"))
        session["user_id"] = user["id"]
        session["username"] = user["username"]
        session["role"] = user["role"]
        flash(f"Welcome back, {user['username']}!", "success")
        if user["role"] == "admin":
            return redirect(url_for("admin_dashboard"))
        return redirect(url_for("dashboard"))
    return render_template("login.html")


@app.route("/logout")
def logout():
    session.clear()
    flash("Logged out.", "success")
    return redirect(url_for("login"))


@app.route("/dashboard")
@login_required
def dashboard():
    data = load_json(SUBS_FILE, {"subscriptions": []})
    subs = [enrich_subscription(s) for s in data["subscriptions"]
            if s.get("user_id") == session["user_id"]]
    subs.sort(key=lambda s: (s["days_left"] is None, s["days_left"]))
    stats = {
        "total": len(subs),
        "monthly_cost": sum(s["cost"] for s in subs if s["period"] == "Monthly"),
        "annual_cost": sum(s["cost"] for s in subs if s["period"] == "Annual"),
        "upcoming": sum(1 for s in subs if s["alert"] == "Upcoming"),
        "expired": sum(1 for s in subs if s["alert"] == "Expired"),
    }
    return render_template("dashboard.html", subs=subs, stats=stats)


@app.route("/add", methods=["GET", "POST"])
@login_required
def add_subscription():
    if request.method == "POST":
        service = request.form.get("service", "").strip()
        cost = request.form.get("cost", "0")
        period = request.form.get("period", "Monthly")
        renewal_date = request.form.get("renewal_date", "")
        if not service or not renewal_date:
            flash("Service and renewal date are required.", "error")
            return redirect(url_for("add_subscription"))
        try:
            cost = float(cost)
        except ValueError:
            cost = 0
        data = load_json(SUBS_FILE, {"subscriptions": []})
        new_id = (max([s["id"] for s in data["subscriptions"]], default=0)) + 1
        sub = {
            "id": new_id,
            "user_id": session["user_id"],
            "service": service,
            "cost": cost,
            "period": period,
            "renewal_date": renewal_date,
        }
        sub = enrich_subscription(sub)
        data["subscriptions"].append(sub)
        save_json(SUBS_FILE, data)
        flash(f"{service} added!", "success")
        return redirect(url_for("dashboard"))
    return render_template("add.html")


@app.route("/delete/<int:sub_id>", methods=["POST"])
@login_required
def delete_subscription(sub_id):
    data = load_json(SUBS_FILE, {"subscriptions": []})
    before = len(data["subscriptions"])
    data["subscriptions"] = [
        s for s in data["subscriptions"]
        if not (s["id"] == sub_id and
                (s.get("user_id") == session["user_id"] or session.get("role") == "admin"))
    ]
    if len(data["subscriptions"]) < before:
        save_json(SUBS_FILE, data)
        flash("Subscription removed.", "success")
    else:
        flash("Not allowed.", "error")
    if session.get("role") == "admin":
        return redirect(url_for("admin_dashboard"))
    return redirect(url_for("dashboard"))


@app.route("/admin")
@login_required
@admin_required
def admin_dashboard():
    users = load_json(USERS_FILE, {"users": []})["users"]
    user_map = {u["id"]: u for u in users}
    data = load_json(SUBS_FILE, {"subscriptions": []})
    subs = [enrich_subscription(s) for s in data["subscriptions"]]
    for s in subs:
        u = user_map.get(s.get("user_id"))
        s["owner"] = u["username"] if u else "Unknown"
    subs.sort(key=lambda s: (s["days_left"] is None, s["days_left"]))
    stats = {
        "users": len(users),
        "total_subs": len(subs),
        "upcoming": sum(1 for s in subs if s["alert"] == "Upcoming"),
        "expired": sum(1 for s in subs if s["alert"] == "Expired"),
        "monthly_revenue": sum(s["cost"] for s in subs if s["period"] == "Monthly"),
    }
    return render_template("admin.html", subs=subs, users=users, stats=stats)


@app.route("/api/subscriptions")
@login_required
def api_subscriptions():
    data = load_json(SUBS_FILE, {"subscriptions": []})
    if session.get("role") == "admin":
        subs = [enrich_subscription(s) for s in data["subscriptions"]]
    else:
        subs = [enrich_subscription(s) for s in data["subscriptions"]
                if s.get("user_id") == session["user_id"]]
    return jsonify({"subscriptions": subs})


if __name__ == "__main__":
    init_files()
    app.run(debug=True, host="127.0.0.1", port=5000)
