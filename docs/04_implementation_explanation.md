# 4. Implementation Explanation

## 4.1 System Architecture

The application follows a clean, modular **Model-View-Controller (MVC)-inspired Flask Blueprint architecture**:

- **`app.py` (Application Factory & Middleware):** Initializes the Flask app using `create_app()`, configures session-based CSRF protection (`verify_csrf`), injects template globals (`current_user`, `csrf_token`), registers blueprints, and defines user-friendly `403`, `404`, and `500` error handlers.
- **`config.py` (Configuration):** Centralizes `SECRET_KEY`, `DATABASE_PATH`, and testing flags.
- **`db.py` (Data Access & Schema Initialization):** Manages per-request SQLite connections with `PRAGMA foreign_keys = ON`, creates all four relational tables (`users`, `doctors`, `availability`, `appointments`) along with `idx_unique_active_booking`, and seeds realistic demo accounts and schedules on first startup.
- **`routes/` (Controllers / Blueprints):**
  - `auth.py`: Patient registration, login, logout, `@login_required`, and `@roles_required(...)` decorators.
  - `patient.py`: Landing page, doctor directory with specialization/keyword filters, JSON slots endpoint (`/api/doctors/<id>/slots`), appointment booking, and cancellation.
  - `doctor.py`: Doctor dashboard, appointment filtering, status/notes updates, and weekly availability management (add with overlap detection, pause/enable, delete).
  - `admin.py`: Admin dashboard statistics, full doctor CRUD (add, edit, remove), registered patient overview, and clinic-wide appointment status management.
- **`templates/` & `static/` (Presentation Layer):** Server-rendered Jinja2 HTML templates styled with a custom white/blue/teal CSS stylesheet (`static/css/style.css`) and enhanced with lightweight vanilla JavaScript (`static/js/main.js`) for dynamic slot loading, demo login autofill, mobile menu toggling, and confirmation prompts.

---

## 4.2 Database Design & Double-Booking Prevention

The relational SQLite schema enforces integrity at the database level:

1. **Normalized User-Doctor Separation:** Common identity fields (`full_name`, `email`, `phone`, `password_hash`, `role`) reside in `users`, while medical profile fields (`specialization`, `qualification`, `experience_years`, `consultation_fee`, `bio`, `is_active`) live in `doctors` linked via `user_id UNIQUE REFERENCES users(id) ON DELETE CASCADE`.
2. **Weekly Availability Table:** Each row in `availability` represents a consultation time window (`start_time` to `end_time`) on a specific `day_of_week` for a doctor, with `UNIQUE(doctor_id, day_of_week, start_time, end_time)`.
3. **Partial Unique Index for Conflict-Free Booking:**
   ```sql
   CREATE UNIQUE INDEX IF NOT EXISTS idx_unique_active_booking
   ON appointments(doctor_id, appointment_date, time_slot)
   WHERE status != 'Cancelled';
   ```
   - This guarantees that two active (`Pending`, `Confirmed`, or `Completed`) appointments can never exist for the same doctor, date, and time slot.
   - When an appointment is cancelled (`status = 'Cancelled'`), the record remains preserved in history while automatically freeing that slot for other patients.
   - `routes/patient.py` checks slot availability before insertion and also catches `sqlite3.IntegrityError` to handle concurrent booking attempts gracefully.

---

## 4.3 Security & Validation Measures

- **Password Hashing:** All user passwords are hashed using `werkzeug.security.generate_password_hash` and verified with `check_password_hash`. Plaintext passwords are never stored in the database.
- **Role-Based Authorization:** Protected routes validate both authenticated session presence and user role (`patient`, `doctor`, `admin`).
- **CSRF Protection:** All HTML POST forms include a hidden `_csrf_token` validated against the user's session token in `app.before_request`.
- **Input Validation:** Email regex validation, 10–15 digit phone checks, minimum 6-character passwords, future/today date validation, start/end time ordering, and overlap detection protect every write endpoint.
