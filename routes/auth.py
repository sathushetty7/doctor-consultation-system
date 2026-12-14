import re
import sqlite3
from functools import wraps
from urllib.parse import urlparse
from flask import (
    Blueprint,
    flash,
    redirect,
    render_template,
    request,
    session,
    url_for,
)
from werkzeug.security import check_password_hash, generate_password_hash

from db import get_db

auth_bp = Blueprint("auth", __name__)

EMAIL_REGEX = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


def is_valid_email(email: str) -> bool:
    return bool(EMAIL_REGEX.match(email or ""))


def normalize_phone(phone: str) -> str:
    return re.sub(r"[\s\-\+\(\)]", "", phone or "")


def is_valid_phone(phone: str) -> bool:
    digits = normalize_phone(phone)
    return digits.isdigit() and 10 <= len(digits) <= 15


def is_safe_redirect_url(target: str) -> bool:
    if not target:
        return False
    parsed = urlparse(target)
    return not parsed.netloc and not parsed.scheme and target.startswith("/")


def login_required(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        if "user_id" not in session:
            flash("Please log in to continue.", "warning")
            return redirect(url_for("auth.login", next=request.path))
        return view(*args, **kwargs)

    return wrapped


def roles_required(*allowed_roles):
    def decorator(view):
        @wraps(view)
        def wrapped(*args, **kwargs):
            if "user_id" not in session:
                flash("Please log in to continue.", "warning")
                return redirect(url_for("auth.login", next=request.path))
            if session.get("role") not in allowed_roles:
                flash("You do not have permission to access that page.", "danger")
                return redirect(redirect_for_role(session.get("role")))
            return view(*args, **kwargs)

        return wrapped

    return decorator


def redirect_for_role(role: str) -> str:
    if role == "admin":
        return url_for("admin.dashboard")
    if role == "doctor":
        return url_for("doctor.dashboard")
    if role == "patient":
        return url_for("patient.doctors")
    return url_for("patient.index")


@auth_bp.route("/login", methods=["GET", "POST"])
def login():
    if "user_id" in session:
        return redirect(redirect_for_role(session.get("role")))

    if request.method == "POST":
        email = (request.form.get("email") or "").strip().lower()
        password = request.form.get("password") or ""
        next_url = request.form.get("next") or request.args.get("next") or ""

        if not email or not password:
            flash("Email and password are required.", "danger")
            return render_template("login.html", email=email, next_url=next_url), 400

        db = get_db()
        user = db.execute(
            "SELECT id, full_name, email, phone, password_hash, role FROM users WHERE email = ?",
            (email,),
        ).fetchone()

        if user is None or not check_password_hash(user["password_hash"], password):
            flash("Invalid email or password. Please try again.", "danger")
            return render_template("login.html", email=email, next_url=next_url), 401

        if user["role"] == "doctor":
            doc = db.execute(
                "SELECT is_active FROM doctors WHERE user_id = ?", (user["id"],)
            ).fetchone()
            if doc is None or doc["is_active"] == 0:
                flash(
                    "Your doctor account is currently inactive. Please contact the administrator.",
                    "danger",
                )
                return render_template("login.html", email=email, next_url=next_url), 403

        session.clear()
        session["user_id"] = user["id"]
        session["full_name"] = user["full_name"]
        session["email"] = user["email"]
        session["role"] = user["role"]

        flash(f"Welcome back, {user['full_name']}!", "success")
        if is_safe_redirect_url(next_url):
            return redirect(next_url)
        return redirect(redirect_for_role(user["role"]))

    next_url = request.args.get("next", "")
    return render_template("login.html", email="", next_url=next_url)


@auth_bp.route("/register", methods=["GET", "POST"])
def register():
    if "user_id" in session:
        return redirect(redirect_for_role(session.get("role")))

    if request.method == "POST":
        full_name = (request.form.get("full_name") or "").strip()
        email = (request.form.get("email") or "").strip().lower()
        phone = (request.form.get("phone") or "").strip()
        password = request.form.get("password") or ""
        confirm_password = request.form.get("confirm_password") or ""

        errors = []
        if len(full_name) < 2 or len(full_name) > 100:
            errors.append("Full name must be between 2 and 100 characters.")
        if not is_valid_email(email):
            errors.append("Please enter a valid email address.")
        if not is_valid_phone(phone):
            errors.append("Phone number must contain 10 to 15 digits.")
        if len(password) < 6:
            errors.append("Password must be at least 6 characters long.")
        if password != confirm_password:
            errors.append("Passwords do not match.")

        if errors:
            for err in errors:
                flash(err, "danger")
            return (
                render_template(
                    "register.html",
                    full_name=full_name,
                    email=email,
                    phone=phone,
                ),
                400,
            )

        db = get_db()
        try:
            db.execute(
                """
                INSERT INTO users (full_name, email, phone, password_hash, role)
                VALUES (?, ?, ?, ?, 'patient')
                """,
                (
                    full_name,
                    email,
                    normalize_phone(phone),
                    generate_password_hash(password),
                ),
            )
            db.commit()
        except sqlite3.IntegrityError:
            flash("An account with this email address already exists.", "danger")
            return (
                render_template(
                    "register.html",
                    full_name=full_name,
                    email=email,
                    phone=phone,
                ),
                409,
            )

        flash(
            "Registration successful! Please log in with your email and password.",
            "success",
        )
        return redirect(url_for("auth.login"))

    return render_template("register.html", full_name="", email="", phone="")


@auth_bp.route("/logout", methods=["POST"])
def logout():
    session.clear()
    flash("You have been logged out successfully.", "info")
    return redirect(url_for("patient.index"))
