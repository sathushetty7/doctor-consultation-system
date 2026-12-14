# 2. Functional and Non-Functional Requirements

## 2.1 Functional Requirements

### FR-1: Authentication & User Management
- **FR-1.1:** New patients shall be able to register by providing full name, unique email address, phone number, and password.
- **FR-1.2:** Registered users (Patient, Doctor, Admin) shall authenticate via email and password, with passwords stored as cryptographic hashes (`Werkzeug`).
- **FR-1.3:** The system shall enforce role-based access control so users can only access routes permitted for their role.

### FR-2: Patient Module
- **FR-2.1:** Patients (and visitors) shall view a directory of active doctors showing specialization, qualification, experience, consultation fee, and available days.
- **FR-2.2:** Patients shall filter doctors by specialization and search by doctor name or qualification.
- **FR-2.3:** Logged-in patients shall select an appointment date (`>= today`) and dynamically view open vs. already-booked time slots for that doctor.
- **FR-2.4:** Patients shall book an available time slot by providing a brief reason/symptoms description.
- **FR-2.5:** The system shall prevent double booking of the same doctor, date, and active time slot.
- **FR-2.6:** Patients shall view their appointment history and cancel `Pending` or `Confirmed` appointments.

### FR-3: Doctor Module
- **FR-3.1:** Doctors shall view summary counts and a filterable list of their scheduled appointments.
- **FR-3.2:** Doctors shall update appointment statuses (`Pending`, `Confirmed`, `Completed`, `Cancelled`) and add optional consultation notes.
- **FR-3.3:** Doctors shall add new weekly availability slots (day of week, start time, end time), with validation against overlapping slots.
- **FR-3.4:** Doctors shall pause/enable or delete their availability slots.

### FR-4: Admin Module
- **FR-4.1:** Administrators shall view dashboard statistics (active/total doctors, registered patients, total appointments, today's bookings, and status breakdown).
- **FR-4.2:** Administrators shall add new doctors (with optional default weekday schedule), edit doctor profiles/active status, and remove doctors.
- **FR-4.3:** Administrators shall view the list of registered patients and their booking counts.
- **FR-4.4:** Administrators shall view, filter, and update the status of all clinic appointments.

---

## 2.2 Non-Functional Requirements

- **NFR-1 (Usability):** Clean white, blue, and teal healthcare interface with clear labels, consistent spacing, and responsive navigation across desktop and mobile viewports.
- **NFR-2 (Security):** Passwords must be hashed using Werkzeug (`scrypt`/`pbkdf2`); POST forms must validate CSRF tokens; SQL queries must use parameterized placeholders to prevent SQL injection.
- **NFR-3 (Data Integrity):** SQLite foreign keys (`PRAGMA foreign_keys = ON`), `CHECK` constraints, and a partial unique index (`idx_unique_active_booking`) must guarantee relational consistency and conflict-free bookings.
- **NFR-4 (Reliability & Validation):** Both client-side HTML5 checks and server-side validation must catch invalid emails, short passwords, past dates, overlapping slots, and missing fields with clear error messages.
- **NFR-5 (Portability & Minimal Dependencies):** Runs locally on Python 3 with only `Flask` and `Werkzeug` as external dependencies and SQLite as an embedded zero-configuration database.
- **NFR-6 (Maintainability):** Modular architecture separating configuration (`config.py`), database layer (`db.py`), route blueprints (`routes/`), templates (`templates/`), and static assets (`static/`).
