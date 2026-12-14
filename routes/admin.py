import sqlite3
from datetime import date
from flask import (
    Blueprint,
    flash,
    redirect,
    render_template,
    request,
    url_for,
)
from werkzeug.security import generate_password_hash

from db import APPOINTMENT_STATUSES, SPECIALIZATIONS, get_db
from routes.auth import (
    is_valid_email,
    is_valid_phone,
    login_required,
    normalize_phone,
    roles_required,
)

admin_bp = Blueprint("admin", __name__, url_prefix="/admin")

DEFAULT_SLOTS = [
    ("09:30", "10:00"),
    ("10:00", "10:30"),
    ("10:30", "11:00"),
    ("16:00", "16:30"),
]
DEFAULT_DAYS = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday"]


@admin_bp.route("/dashboard")
@login_required
@roles_required("admin")
def dashboard():
    db = get_db()
    today_iso = date.today().isoformat()

    stats = {
        "total_doctors": db.execute("SELECT COUNT(*) FROM doctors").fetchone()[0],
        "active_doctors": db.execute(
            "SELECT COUNT(*) FROM doctors WHERE is_active = 1"
        ).fetchone()[0],
        "total_patients": db.execute(
            "SELECT COUNT(*) FROM users WHERE role = 'patient'"
        ).fetchone()[0],
        "total_appointments": db.execute(
            "SELECT COUNT(*) FROM appointments"
        ).fetchone()[0],
        "today_appointments": db.execute(
            "SELECT COUNT(*) FROM appointments WHERE appointment_date = ? AND status != 'Cancelled'",
            (today_iso,),
        ).fetchone()[0],
        "pending_appointments": db.execute(
            "SELECT COUNT(*) FROM appointments WHERE status = 'Pending'"
        ).fetchone()[0],
        "confirmed_appointments": db.execute(
            "SELECT COUNT(*) FROM appointments WHERE status = 'Confirmed'"
        ).fetchone()[0],
        "completed_appointments": db.execute(
            "SELECT COUNT(*) FROM appointments WHERE status = 'Completed'"
        ).fetchone()[0],
        "cancelled_appointments": db.execute(
            "SELECT COUNT(*) FROM appointments WHERE status = 'Cancelled'"
        ).fetchone()[0],
    }

    doctors = db.execute(
        """
        SELECT d.id, d.user_id, u.full_name, u.email, u.phone,
               d.specialization, d.qualification, d.experience_years,
               d.consultation_fee, d.bio, d.is_active,
               (SELECT COUNT(*) FROM appointments a WHERE a.doctor_id = d.id) AS appointment_count
        FROM doctors d
        JOIN users u ON d.user_id = u.id
        ORDER BY d.is_active DESC, u.full_name ASC
        """
    ).fetchall()

    patients = db.execute(
        """
        SELECT u.id, u.full_name, u.email, u.phone, u.created_at,
               (SELECT COUNT(*) FROM appointments a WHERE a.patient_id = u.id) AS appointment_count
        FROM users u
        WHERE u.role = 'patient'
        ORDER BY u.created_at DESC, u.full_name ASC
        """
    ).fetchall()

    appt_status_filter = (request.args.get("status") or "").strip()
    appt_doctor_filter = (request.args.get("doctor_id") or "").strip()

    appt_query = """
        SELECT a.id, a.appointment_date, a.time_slot, a.reason, a.status,
               a.doctor_notes, a.created_at,
               pu.full_name AS patient_name, pu.phone AS patient_phone,
               du.full_name AS doctor_name, d.specialization, d.id AS doctor_id
        FROM appointments a
        JOIN users pu ON a.patient_id = pu.id
        JOIN doctors d ON a.doctor_id = d.id
        JOIN users du ON d.user_id = du.id
        WHERE 1=1
    """
    params = []
    if appt_status_filter in APPOINTMENT_STATUSES:
        appt_query += " AND a.status = ?"
        params.append(appt_status_filter)
    if appt_doctor_filter.isdigit():
        appt_query += " AND d.id = ?"
        params.append(int(appt_doctor_filter))

    appt_query += " ORDER BY a.appointment_date DESC, a.time_slot ASC"
    appointments = db.execute(appt_query, params).fetchall()

    edit_doctor_id = request.args.get("edit_doctor")
    editing_doctor = None
    if edit_doctor_id and edit_doctor_id.isdigit():
        editing_doctor = db.execute(
            """
            SELECT d.id, d.user_id, u.full_name, u.email, u.phone,
                   d.specialization, d.qualification, d.experience_years,
                   d.consultation_fee, d.bio, d.is_active
            FROM doctors d
            JOIN users u ON d.user_id = u.id
            WHERE d.id = ?
            """,
            (int(edit_doctor_id),),
        ).fetchone()

    return render_template(
        "admin_dashboard.html",
        stats=stats,
        doctors=doctors,
        patients=patients,
        appointments=appointments,
        specializations=SPECIALIZATIONS,
        statuses=APPOINTMENT_STATUSES,
        appt_status_filter=appt_status_filter,
        appt_doctor_filter=appt_doctor_filter,
        editing_doctor=editing_doctor,
    )


@admin_bp.route("/doctors/add", methods=["POST"])
@login_required
@roles_required("admin")
def add_doctor():
    full_name = (request.form.get("full_name") or "").strip()
    email = (request.form.get("email") or "").strip().lower()
    phone = (request.form.get("phone") or "").strip()
    password = request.form.get("password") or ""
    specialization = (request.form.get("specialization") or "").strip()
    qualification = (request.form.get("qualification") or "").strip()
    exp_raw = (request.form.get("experience_years") or "").strip()
    fee_raw = (request.form.get("consultation_fee") or "").strip()
    bio = (request.form.get("bio") or "").strip()
    create_default_schedule = request.form.get("default_schedule") == "on"

    errors = []
    if len(full_name) < 2 or len(full_name) > 100:
        errors.append("Doctor name must be between 2 and 100 characters.")
    if not is_valid_email(email):
        errors.append("Please provide a valid email address.")
    if not is_valid_phone(phone):
        errors.append("Phone number must contain 10 to 15 digits.")
    if len(password) < 6:
        errors.append("Initial password must be at least 6 characters long.")
    if not specialization:
        errors.append("Specialization is required.")
    if not qualification:
        errors.append("Qualification is required.")

    try:
        experience_years = int(exp_raw)
        if experience_years < 0 or experience_years > 70:
            errors.append("Experience years must be between 0 and 70.")
    except ValueError:
        experience_years = 0
        errors.append("Experience years must be a valid whole number.")

    try:
        consultation_fee = int(fee_raw)
        if consultation_fee < 0 or consultation_fee > 50000:
            errors.append("Consultation fee must be between 0 and 50000.")
    except ValueError:
        consultation_fee = 500
        errors.append("Consultation fee must be a valid whole number.")

    if errors:
        for err in errors:
            flash(err, "danger")
        return redirect(url_for("admin.dashboard") + "#doctors"), 400

    db = get_db()
    try:
        u_cur = db.execute(
            """
            INSERT INTO users (full_name, email, phone, password_hash, role)
            VALUES (?, ?, ?, ?, 'doctor')
            """,
            (
                full_name,
                email,
                normalize_phone(phone),
                generate_password_hash(password),
            ),
        )
        user_id = u_cur.lastrowid

        d_cur = db.execute(
            """
            INSERT INTO doctors (
                user_id, specialization, qualification,
                experience_years, consultation_fee, bio, is_active
            )
            VALUES (?, ?, ?, ?, ?, ?, 1)
            """,
            (
                user_id,
                specialization,
                qualification,
                experience_years,
                consultation_fee,
                bio[:500],
            ),
        )
        doctor_id = d_cur.lastrowid

        if create_default_schedule:
            for day in DEFAULT_DAYS:
                for start_t, end_t in DEFAULT_SLOTS:
                    db.execute(
                        """
                        INSERT INTO availability (doctor_id, day_of_week, start_time, end_time, is_available)
                        VALUES (?, ?, ?, ?, 1)
                        """,
                        (doctor_id, day, start_t, end_t),
                    )

        db.commit()
    except sqlite3.IntegrityError:
        db.rollback()
        flash("A user with this email address already exists.", "danger")
        return redirect(url_for("admin.dashboard") + "#doctors"), 409

    flash(f"{full_name} added successfully.", "success")
    return redirect(url_for("admin.dashboard") + "#doctors")


@admin_bp.route("/doctors/<int:doctor_id>/edit", methods=["POST"])
@login_required
@roles_required("admin")
def edit_doctor(doctor_id):
    db = get_db()
    doctor = db.execute(
        "SELECT id, user_id FROM doctors WHERE id = ?", (doctor_id,)
    ).fetchone()
    if doctor is None:
        flash("Doctor not found.", "danger")
        return redirect(url_for("admin.dashboard") + "#doctors"), 404

    full_name = (request.form.get("full_name") or "").strip()
    email = (request.form.get("email") or "").strip().lower()
    phone = (request.form.get("phone") or "").strip()
    specialization = (request.form.get("specialization") or "").strip()
    qualification = (request.form.get("qualification") or "").strip()
    exp_raw = (request.form.get("experience_years") or "").strip()
    fee_raw = (request.form.get("consultation_fee") or "").strip()
    bio = (request.form.get("bio") or "").strip()
    is_active = 1 if request.form.get("is_active") == "1" else 0

    errors = []
    if len(full_name) < 2 or len(full_name) > 100:
        errors.append("Doctor name must be between 2 and 100 characters.")
    if not is_valid_email(email):
        errors.append("Please provide a valid email address.")
    if not is_valid_phone(phone):
        errors.append("Phone number must contain 10 to 15 digits.")
    if not specialization:
        errors.append("Specialization is required.")
    if not qualification:
        errors.append("Qualification is required.")

    try:
        experience_years = int(exp_raw)
        if experience_years < 0 or experience_years > 70:
            errors.append("Experience years must be between 0 and 70.")
    except ValueError:
        experience_years = 0
        errors.append("Experience years must be a valid whole number.")

    try:
        consultation_fee = int(fee_raw)
        if consultation_fee < 0 or consultation_fee > 50000:
            errors.append("Consultation fee must be between 0 and 50000.")
    except ValueError:
        consultation_fee = 500
        errors.append("Consultation fee must be a valid whole number.")

    if errors:
        for err in errors:
            flash(err, "danger")
        return redirect(url_for("admin.dashboard", edit_doctor=doctor_id) + "#doctors"), 400

    try:
        db.execute(
            """
            UPDATE users
            SET full_name = ?, email = ?, phone = ?
            WHERE id = ?
            """,
            (full_name, email, normalize_phone(phone), doctor["user_id"]),
        )
        db.execute(
            """
            UPDATE doctors
            SET specialization = ?, qualification = ?, experience_years = ?,
                consultation_fee = ?, bio = ?, is_active = ?
            WHERE id = ?
            """,
            (
                specialization,
                qualification,
                experience_years,
                consultation_fee,
                bio[:500],
                is_active,
                doctor_id,
            ),
        )
        db.commit()
    except sqlite3.IntegrityError:
        db.rollback()
        flash("Another account already uses that email address.", "danger")
        return redirect(url_for("admin.dashboard", edit_doctor=doctor_id) + "#doctors"), 409

    flash(f"Updated profile for {full_name}.", "success")
    return redirect(url_for("admin.dashboard") + "#doctors")


@admin_bp.route("/doctors/<int:doctor_id>/delete", methods=["POST"])
@login_required
@roles_required("admin")
def delete_doctor(doctor_id):
    db = get_db()
    doctor = db.execute(
        """
        SELECT d.id, d.user_id, u.full_name
        FROM doctors d
        JOIN users u ON d.user_id = u.id
        WHERE d.id = ?
        """,
        (doctor_id,),
    ).fetchone()

    if doctor is None:
        flash("Doctor not found.", "danger")
        return redirect(url_for("admin.dashboard") + "#doctors"), 404

    db.execute("DELETE FROM users WHERE id = ?", (doctor["user_id"],))
    db.commit()
    flash(f"Removed {doctor['full_name']} from the system.", "success")
    return redirect(url_for("admin.dashboard") + "#doctors")


@admin_bp.route("/appointments/<int:appointment_id>/status", methods=["POST"])
@login_required
@roles_required("admin")
def update_appointment_status(appointment_id):
    db = get_db()
    new_status = (request.form.get("status") or "").strip()

    if new_status not in APPOINTMENT_STATUSES:
        flash("Invalid appointment status selected.", "danger")
        return redirect(url_for("admin.dashboard") + "#appointments"), 400

    appt = db.execute(
        "SELECT id FROM appointments WHERE id = ?", (appointment_id,)
    ).fetchone()
    if appt is None:
        flash("Appointment not found.", "danger")
        return redirect(url_for("admin.dashboard") + "#appointments"), 404

    try:
        db.execute(
            "UPDATE appointments SET status = ? WHERE id = ?",
            (new_status, appointment_id),
        )
        db.commit()
    except sqlite3.IntegrityError:
        flash(
            "Cannot restore this appointment because another active booking already occupies that slot.",
            "danger",
        )
        return redirect(url_for("admin.dashboard") + "#appointments"), 409

    flash(f"Appointment #{appointment_id} updated to {new_status}.", "success")
    return redirect(url_for("admin.dashboard") + "#appointments")
