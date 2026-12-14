import re
import sqlite3
from flask import (
    Blueprint,
    flash,
    redirect,
    render_template,
    request,
    session,
    url_for,
)

from db import APPOINTMENT_STATUSES, DAYS_OF_WEEK, get_db
from routes.auth import login_required, roles_required

doctor_bp = Blueprint("doctor", __name__, url_prefix="/doctor")

TIME_REGEX = re.compile(r"^([01]\d|2[0-3]):[0-5]\d$")


def get_logged_in_doctor(db):
    return db.execute(
        """
        SELECT d.id, d.user_id, d.specialization, d.qualification,
               d.experience_years, d.consultation_fee, d.bio, d.is_active,
               u.full_name, u.email, u.phone
        FROM doctors d
        JOIN users u ON d.user_id = u.id
        WHERE d.user_id = ?
        """,
        (session["user_id"],),
    ).fetchone()


@doctor_bp.route("/dashboard")
@login_required
@roles_required("doctor")
def dashboard():
    db = get_db()
    doctor = get_logged_in_doctor(db)
    if doctor is None:
        flash("Doctor profile not found.", "danger")
        return redirect(url_for("patient.index"))

    status_filter = (request.args.get("status") or "").strip()
    date_filter = (request.args.get("date") or "").strip()

    appt_query = """
        SELECT a.id, a.appointment_date, a.time_slot, a.reason, a.status,
               a.doctor_notes, a.created_at,
               pu.full_name AS patient_name, pu.email AS patient_email,
               pu.phone AS patient_phone
        FROM appointments a
        JOIN users pu ON a.patient_id = pu.id
        WHERE a.doctor_id = ?
    """
    params = [doctor["id"]]

    if status_filter in APPOINTMENT_STATUSES:
        appt_query += " AND a.status = ?"
        params.append(status_filter)
    if date_filter:
        appt_query += " AND a.appointment_date = ?"
        params.append(date_filter)

    appt_query += " ORDER BY a.appointment_date ASC, a.time_slot ASC"
    appointments = db.execute(appt_query, params).fetchall()

    # Summary stats
    counts = {"total": 0, "Pending": 0, "Confirmed": 0, "Completed": 0, "Cancelled": 0}
    stat_rows = db.execute(
        """
        SELECT status, COUNT(*) AS cnt
        FROM appointments
        WHERE doctor_id = ?
        GROUP BY status
        """,
        (doctor["id"],),
    ).fetchall()
    for row in stat_rows:
        counts[row["status"]] = row["cnt"]
        counts["total"] += row["cnt"]

    day_order_case = (
        "CASE day_of_week "
        + " ".join(f"WHEN '{d}' THEN {idx}" for idx, d in enumerate(DAYS_OF_WEEK))
        + " END"
    )
    availability_slots = db.execute(
        f"""
        SELECT id, day_of_week, start_time, end_time, is_available
        FROM availability
        WHERE doctor_id = ?
        ORDER BY {day_order_case}, start_time ASC
        """,
        (doctor["id"],),
    ).fetchall()

    return render_template(
        "doctor_dashboard.html",
        doctor=doctor,
        appointments=appointments,
        counts=counts,
        availability_slots=availability_slots,
        days_of_week=DAYS_OF_WEEK,
        statuses=APPOINTMENT_STATUSES,
        status_filter=status_filter,
        date_filter=date_filter,
    )


@doctor_bp.route("/appointments/<int:appointment_id>/status", methods=["POST"])
@login_required
@roles_required("doctor")
def update_appointment_status(appointment_id):
    db = get_db()
    doctor = get_logged_in_doctor(db)
    if doctor is None:
        return redirect(url_for("patient.index"))

    new_status = (request.form.get("status") or "").strip()
    doctor_notes = (request.form.get("doctor_notes") or "").strip()

    if new_status not in APPOINTMENT_STATUSES:
        flash("Invalid appointment status selected.", "danger")
        return redirect(url_for("doctor.dashboard")), 400

    appt = db.execute(
        "SELECT id, doctor_id FROM appointments WHERE id = ?",
        (appointment_id,),
    ).fetchone()
    if appt is None or appt["doctor_id"] != doctor["id"]:
        flash("Appointment not found.", "danger")
        return redirect(url_for("doctor.dashboard")), 404

    try:
        db.execute(
            "UPDATE appointments SET status = ?, doctor_notes = ? WHERE id = ?",
            (new_status, doctor_notes[:500], appointment_id),
        )
        db.commit()
    except sqlite3.IntegrityError:
        flash(
            "Cannot reactivate this appointment because another booking already exists for the same date and time slot.",
            "danger",
        )
        return redirect(url_for("doctor.dashboard")), 409

    flash(f"Appointment #{appointment_id} updated to {new_status}.", "success")
    return redirect(url_for("doctor.dashboard"))


@doctor_bp.route("/availability/add", methods=["POST"])
@login_required
@roles_required("doctor")
def add_availability():
    db = get_db()
    doctor = get_logged_in_doctor(db)
    if doctor is None:
        return redirect(url_for("patient.index"))

    day_of_week = (request.form.get("day_of_week") or "").strip()
    start_time = (request.form.get("start_time") or "").strip()
    end_time = (request.form.get("end_time") or "").strip()

    errors = []
    if day_of_week not in DAYS_OF_WEEK:
        errors.append("Please select a valid day of the week.")
    if not TIME_REGEX.match(start_time) or not TIME_REGEX.match(end_time):
        errors.append("Please enter valid start and end times in HH:MM format.")
    elif start_time >= end_time:
        errors.append("End time must be later than start time.")

    if errors:
        for err in errors:
            flash(err, "danger")
        return redirect(url_for("doctor.dashboard") + "#availability"), 400

    # Check overlapping slot on the same day
    overlap = db.execute(
        """
        SELECT id, start_time, end_time
        FROM availability
        WHERE doctor_id = ? AND day_of_week = ?
          AND NOT (end_time <= ? OR start_time >= ?)
        """,
        (doctor["id"], day_of_week, start_time, end_time),
    ).fetchone()

    if overlap:
        flash(
            f"This slot overlaps with existing slot {overlap['start_time']} - {overlap['end_time']} on {day_of_week}.",
            "danger",
        )
        return redirect(url_for("doctor.dashboard") + "#availability"), 409

    db.execute(
        """
        INSERT INTO availability (doctor_id, day_of_week, start_time, end_time, is_available)
        VALUES (?, ?, ?, ?, 1)
        """,
        (doctor["id"], day_of_week, start_time, end_time),
    )
    db.commit()
    flash(
        f"Added availability slot {start_time} - {end_time} on {day_of_week}.",
        "success",
    )
    return redirect(url_for("doctor.dashboard") + "#availability")


@doctor_bp.route("/availability/<int:slot_id>/toggle", methods=["POST"])
@login_required
@roles_required("doctor")
def toggle_availability(slot_id):
    db = get_db()
    doctor = get_logged_in_doctor(db)
    if doctor is None:
        return redirect(url_for("patient.index"))

    slot = db.execute(
        "SELECT id, doctor_id, is_available FROM availability WHERE id = ?",
        (slot_id,),
    ).fetchone()
    if slot is None or slot["doctor_id"] != doctor["id"]:
        flash("Availability slot not found.", "danger")
        return redirect(url_for("doctor.dashboard") + "#availability"), 404

    new_state = 0 if slot["is_available"] == 1 else 1
    db.execute(
        "UPDATE availability SET is_available = ? WHERE id = ?",
        (new_state, slot_id),
    )
    db.commit()
    state_label = "available" if new_state == 1 else "unavailable"
    flash(f"Time slot marked as {state_label}.", "success")
    return redirect(url_for("doctor.dashboard") + "#availability")


@doctor_bp.route("/availability/<int:slot_id>/delete", methods=["POST"])
@login_required
@roles_required("doctor")
def delete_availability(slot_id):
    db = get_db()
    doctor = get_logged_in_doctor(db)
    if doctor is None:
        return redirect(url_for("patient.index"))

    slot = db.execute(
        "SELECT id, doctor_id FROM availability WHERE id = ?",
        (slot_id,),
    ).fetchone()
    if slot is None or slot["doctor_id"] != doctor["id"]:
        flash("Availability slot not found.", "danger")
        return redirect(url_for("doctor.dashboard") + "#availability"), 404

    db.execute("DELETE FROM availability WHERE id = ?", (slot_id,))
    db.commit()
    flash("Availability slot removed.", "success")
    return redirect(url_for("doctor.dashboard") + "#availability")
