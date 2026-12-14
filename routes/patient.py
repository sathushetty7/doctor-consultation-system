import sqlite3
from datetime import date, datetime, timedelta
from flask import (
    Blueprint,
    abort,
    flash,
    jsonify,
    redirect,
    render_template,
    request,
    session,
    url_for,
)

from db import get_db
from routes.auth import login_required, roles_required

patient_bp = Blueprint("patient", __name__)


def get_slots_for_doctor_on_date(db, doctor_id: int, target_date: date):
    """Return available and booked slot details for a doctor on a given date."""
    day_name = target_date.strftime("%A")
    availability_rows = db.execute(
        """
        SELECT id, start_time, end_time
        FROM availability
        WHERE doctor_id = ? AND day_of_week = ? AND is_available = 1
        ORDER BY start_time ASC
        """,
        (doctor_id, day_name),
    ).fetchall()

    booked_rows = db.execute(
        """
        SELECT time_slot
        FROM appointments
        WHERE doctor_id = ? AND appointment_date = ? AND status != 'Cancelled'
        """,
        (doctor_id, target_date.isoformat()),
    ).fetchall()
    booked_slots = {row["time_slot"] for row in booked_rows}

    slots = []
    for row in availability_rows:
        slot_label = f"{row['start_time']} - {row['end_time']}"
        slots.append(
            {
                "availability_id": row["id"],
                "time_slot": slot_label,
                "booked": slot_label in booked_slots,
            }
        )
    return day_name, slots


@patient_bp.route("/")
def index():
    db = get_db()
    featured_doctors = db.execute(
        """
        SELECT d.id, u.full_name, d.specialization, d.qualification,
               d.experience_years, d.consultation_fee, d.bio
        FROM doctors d
        JOIN users u ON d.user_id = u.id
        WHERE d.is_active = 1
        ORDER BY d.experience_years DESC, u.full_name ASC
        LIMIT 6
        """
    ).fetchall()

    specializations = [
        row["specialization"]
        for row in db.execute(
            """
            SELECT DISTINCT specialization
            FROM doctors
            WHERE is_active = 1
            ORDER BY specialization ASC
            """
        ).fetchall()
    ]

    stats = {
        "doctors_count": db.execute(
            "SELECT COUNT(*) FROM doctors WHERE is_active = 1"
        ).fetchone()[0],
        "specializations_count": len(specializations),
        "appointments_count": db.execute(
            "SELECT COUNT(*) FROM appointments"
        ).fetchone()[0],
    }

    return render_template(
        "index.html",
        featured_doctors=featured_doctors,
        specializations=specializations,
        stats=stats,
    )


@patient_bp.route("/doctors")
def doctors():
    db = get_db()
    selected_spec = (request.args.get("specialization") or "").strip()
    search_query = (request.args.get("q") or "").strip()

    query = """
        SELECT d.id, u.full_name, u.email, u.phone, d.specialization,
               d.qualification, d.experience_years, d.consultation_fee, d.bio
        FROM doctors d
        JOIN users u ON d.user_id = u.id
        WHERE d.is_active = 1
    """
    params = []

    if selected_spec:
        query += " AND d.specialization = ?"
        params.append(selected_spec)

    if search_query:
        like_term = f"%{search_query}%"
        query += (
            " AND (u.full_name LIKE ? OR d.specialization LIKE ? OR d.qualification LIKE ?)"
        )
        params.extend([like_term, like_term, like_term])

    query += " ORDER BY u.full_name ASC"
    doctor_list = db.execute(query, params).fetchall()

    # Fetch active working days per doctor for card display
    doctor_days = {}
    avail_rows = db.execute(
        """
        SELECT DISTINCT doctor_id, day_of_week
        FROM availability
        WHERE is_available = 1
        """
    ).fetchall()
    for row in avail_rows:
        doctor_days.setdefault(row["doctor_id"], []).append(row["day_of_week"][:3])

    specializations = [
        row["specialization"]
        for row in db.execute(
            """
            SELECT DISTINCT specialization
            FROM doctors
            WHERE is_active = 1
            ORDER BY specialization ASC
            """
        ).fetchall()
    ]

    return render_template(
        "doctors.html",
        doctors=doctor_list,
        doctor_days=doctor_days,
        specializations=specializations,
        selected_spec=selected_spec,
        search_query=search_query,
    )


@patient_bp.route("/api/doctors/<int:doctor_id>/slots")
def doctor_slots(doctor_id):
    db = get_db()
    doctor = db.execute(
        "SELECT id, is_active FROM doctors WHERE id = ?", (doctor_id,)
    ).fetchone()
    if doctor is None or doctor["is_active"] == 0:
        return jsonify({"error": "Doctor not found or inactive."}), 404

    date_str = (request.args.get("date") or "").strip()
    if not date_str:
        return jsonify({"error": "Date parameter is required."}), 400

    try:
        target_date = datetime.strptime(date_str, "%Y-%m-%d").date()
    except ValueError:
        return jsonify({"error": "Invalid date format. Expected YYYY-MM-DD."}), 400

    if target_date < date.today():
        return jsonify({"error": "Cannot check slots for a past date."}), 400

    day_name, slots = get_slots_for_doctor_on_date(db, doctor_id, target_date)
    return jsonify(
        {
            "doctor_id": doctor_id,
            "date": target_date.isoformat(),
            "day_of_week": day_name,
            "slots": slots,
        }
    )


@patient_bp.route("/book/<int:doctor_id>", methods=["GET", "POST"])
@login_required
@roles_required("patient")
def book_appointment(doctor_id):
    db = get_db()
    doctor = db.execute(
        """
        SELECT d.id, u.full_name, u.email, d.specialization, d.qualification,
               d.experience_years, d.consultation_fee, d.bio, d.is_active
        FROM doctors d
        JOIN users u ON d.user_id = u.id
        WHERE d.id = ?
        """,
        (doctor_id,),
    ).fetchone()

    if doctor is None or doctor["is_active"] == 0:
        abort(404)

    today_date = date.today()
    default_date = (today_date + timedelta(days=1)).isoformat()

    if request.method == "POST":
        date_str = (request.form.get("appointment_date") or "").strip()
        time_slot = (request.form.get("time_slot") or "").strip()
        reason = (request.form.get("reason") or "").strip()

        errors = []
        target_date = None
        if not date_str:
            errors.append("Please select an appointment date.")
        else:
            try:
                target_date = datetime.strptime(date_str, "%Y-%m-%d").date()
                if target_date < today_date:
                    errors.append("Appointment date cannot be in the past.")
            except ValueError:
                errors.append("Invalid appointment date format.")

        if not time_slot:
            errors.append("Please select an available time slot.")

        if len(reason) < 3 or len(reason) > 500:
            errors.append(
                "Please enter a brief reason for your visit (3 to 500 characters)."
            )

        selected_availability_id = None
        if target_date is not None and time_slot:
            day_name, slots = get_slots_for_doctor_on_date(db, doctor_id, target_date)
            matching = [s for s in slots if s["time_slot"] == time_slot]
            if not matching:
                errors.append(
                    f"The selected time slot is not available for {day_name}."
                )
            elif matching[0]["booked"]:
                errors.append(
                    "This time slot has already been booked. Please choose another slot."
                )
            else:
                selected_availability_id = matching[0]["availability_id"]

        if errors:
            for err in errors:
                flash(err, "danger")
            render_date = target_date if target_date and target_date >= today_date else today_date + timedelta(days=1)
            day_name, slots = get_slots_for_doctor_on_date(db, doctor_id, render_date)
            return (
                render_template(
                    "book.html",
                    doctor=doctor,
                    min_date=today_date.isoformat(),
                    selected_date=date_str or render_date.isoformat(),
                    selected_slot=time_slot,
                    reason=reason,
                    day_name=day_name,
                    slots=slots,
                ),
                400,
            )

        try:
            db.execute(
                """
                INSERT INTO appointments (
                    patient_id, doctor_id, availability_id,
                    appointment_date, time_slot, reason, status
                )
                VALUES (?, ?, ?, ?, ?, ?, 'Pending')
                """,
                (
                    session["user_id"],
                    doctor_id,
                    selected_availability_id,
                    target_date.isoformat(),
                    time_slot,
                    reason,
                ),
            )
            db.commit()
        except sqlite3.IntegrityError:
            flash(
                "This time slot was just booked by another patient. Please select a different slot.",
                "danger",
            )
            day_name, slots = get_slots_for_doctor_on_date(db, doctor_id, target_date)
            return (
                render_template(
                    "book.html",
                    doctor=doctor,
                    min_date=today_date.isoformat(),
                    selected_date=target_date.isoformat(),
                    selected_slot="",
                    reason=reason,
                    day_name=day_name,
                    slots=slots,
                ),
                409,
            )

        flash(
            f"Appointment booked with {doctor['full_name']} on {target_date.isoformat()} ({time_slot}).",
            "success",
        )
        return redirect(url_for("patient.my_appointments"))

    requested_date = (request.args.get("date") or default_date).strip()
    try:
        selected_date_obj = datetime.strptime(requested_date, "%Y-%m-%d").date()
        if selected_date_obj < today_date:
            selected_date_obj = today_date + timedelta(days=1)
    except ValueError:
        selected_date_obj = today_date + timedelta(days=1)

    day_name, slots = get_slots_for_doctor_on_date(db, doctor_id, selected_date_obj)
    return render_template(
        "book.html",
        doctor=doctor,
        min_date=today_date.isoformat(),
        selected_date=selected_date_obj.isoformat(),
        selected_slot="",
        reason="",
        day_name=day_name,
        slots=slots,
    )


@patient_bp.route("/patient/appointments")
@login_required
@roles_required("patient")
def my_appointments():
    db = get_db()
    status_filter = (request.args.get("status") or "").strip()

    query = """
        SELECT a.id, a.appointment_date, a.time_slot, a.reason, a.status,
               a.doctor_notes, a.created_at,
               du.full_name AS doctor_name, d.specialization, d.consultation_fee,
               d.id AS doctor_id
        FROM appointments a
        JOIN doctors d ON a.doctor_id = d.id
        JOIN users du ON d.user_id = du.id
        WHERE a.patient_id = ?
    """
    params = [session["user_id"]]

    if status_filter in ("Pending", "Confirmed", "Completed", "Cancelled"):
        query += " AND a.status = ?"
        params.append(status_filter)

    query += " ORDER BY a.appointment_date DESC, a.time_slot ASC"
    appointments = db.execute(query, params).fetchall()

    return render_template(
        "patient_appointments.html",
        appointments=appointments,
        status_filter=status_filter,
    )


@patient_bp.route(
    "/patient/appointments/<int:appointment_id>/cancel", methods=["POST"]
)
@login_required
@roles_required("patient")
def cancel_appointment(appointment_id):
    db = get_db()
    appt = db.execute(
        "SELECT id, patient_id, status FROM appointments WHERE id = ?",
        (appointment_id,),
    ).fetchone()

    if appt is None or appt["patient_id"] != session["user_id"]:
        flash("Appointment not found.", "danger")
        return redirect(url_for("patient.my_appointments")), 404

    if appt["status"] not in ("Pending", "Confirmed"):
        flash(
            f"Cannot cancel an appointment that is already {appt['status']}.",
            "warning",
        )
        return redirect(url_for("patient.my_appointments")), 400

    db.execute(
        "UPDATE appointments SET status = 'Cancelled' WHERE id = ?",
        (appointment_id,),
    )
    db.commit()
    flash("Appointment cancelled successfully.", "success")
    return redirect(url_for("patient.my_appointments"))
