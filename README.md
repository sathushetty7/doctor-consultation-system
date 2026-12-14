# CareBook — Doctor Consultation Booking System

A complete, functional **Doctor Consultation Booking System** built for the **Software Engineering and Project Management (SEPM) AAT-2** project (**USN: 43**).

The application enables patients to discover doctors by specialization, check real-time slot availability, and book or cancel consultation appointments, while giving doctors and administrators dedicated portals to manage schedules, appointments, and clinic records.

---

## Technology Stack

- **Frontend:** HTML5, CSS3, Vanilla JavaScript (Jinja2 templates)
- **Backend:** Python Flask (`Flask`, `Werkzeug`)
- **Database:** SQLite3 (relational schema with foreign keys and partial unique index)

---

## Project Structure

```text
doctor-consultation-system/
├── app.py                   # Flask app factory, CSRF protection & error handlers
├── config.py                # Configuration settings
├── db.py                    # SQLite connection, schema creation & realistic seed data
├── requirements.txt         # Minimal Python dependencies
├── routes/
│   ├── __init__.py
│   ├── auth.py              # Login, registration, logout & role-based decorators
│   ├── patient.py           # Doctor directory, slot API, booking & cancellation
│   ├── doctor.py            # Doctor dashboard, status updates & availability CRUD
│   └── admin.py             # Admin stats, doctor CRUD, patient & appointment management
├── templates/
│   ├── base.html
│   ├── index.html
│   ├── login.html
│   ├── register.html
│   ├── doctors.html
│   ├── book.html
│   ├── patient_appointments.html
│   ├── doctor_dashboard.html
│   ├── admin_dashboard.html
│   └── error.html
├── static/
│   ├── css/style.css        # White, blue & teal healthcare stylesheet
│   └── js/main.js           # Dynamic slot loading, demo autofill & UI helpers
├── docs/                    # SEPM documentation & Mermaid diagrams
│   ├── README.md
│   ├── 01_problem_statement_and_objectives.md
│   ├── 02_requirements_specification.md
│   ├── 03_system_diagrams.md
│   ├── 04_implementation_explanation.md
│   ├── 05_software_testing_and_test_cases.md
│   └── 06_conclusion_and_references.md
└── tests/
    └── test_app.py          # Automated unit & integration tests
```

---

## Core Features

### Patient Module
- Patient registration and secure login (hashed passwords).
- Browse available doctors with qualification, experience, fee, and working days.
- Filter doctors by specialization or search keyword.
- Select an appointment date and dynamically view available vs. booked 30-minute time slots.
- Book appointments (double-booking prevented at both application and SQLite database levels).
- View appointment history, doctor notes, and cancel upcoming appointments.

### Doctor Module
- Doctor login and personal dashboard with appointment counts.
- View and filter scheduled appointments by status or date.
- Update appointment status (`Pending`, `Confirmed`, `Completed`, `Cancelled`) and add consultation notes.
- Manage weekly consultation availability (add slots with overlap validation, pause/enable, delete).

### Admin Module
- Dashboard statistics (active/total doctors, registered patients, total & today's bookings, status breakdown).
- Add, edit, activate/deactivate, and remove doctors.
- View registered patients and their booking counts.
- View, filter, and update statuses across all clinic appointments.

---

## Installation & Execution

1. **Navigate to the project directory:**
   ```bash
   cd doctor-consultation-system
   ```

2. **(Optional) Create and activate a virtual environment:**
   ```bash
   python3 -m venv .venv
   source .venv/bin/activate   # On macOS/Linux
   # .venv\Scripts\activate    # On Windows
   ```

3. **Install dependencies:**
   ```bash
   pip install -r requirements.txt
   ```

4. **Run the application:**
   ```bash
   python3 app.py
   ```
   The SQLite database (`consultation.db`) is automatically created and populated with sample doctors, patients, schedules, and appointments on first launch.

5. **Open in browser:**
   Visit `http://127.0.0.1:5001` (or `http://localhost:5001`). Port `5001` is used by default to avoid macOS AirPlay Receiver conflicts on port `5000`, and can be overridden with the `PORT` environment variable.

---

## Demo Login Credentials

You can also click the **Fill** buttons directly on the `/login` page.

| Role | Email | Password |
|---|---|---|
| **Patient** | `aarav.sharma@example.com` | `Patient@123` |
| **Patient** | `priya.nair@example.com` | `Patient@123` |
| **Doctor** | `ananya.rao@carebook.local` | `Doctor@123` |
| **Doctor** | `vikram.deshmukh@carebook.local` | `Doctor@123` |
| **Admin** | `admin@carebook.local` | `Admin@123` |

---

## Running Automated Tests

Run the test suite using Python's built-in `unittest` runner (or `pytest`):

```bash
python3 -m unittest discover -s tests -v
```
