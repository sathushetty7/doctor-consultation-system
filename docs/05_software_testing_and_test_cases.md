# 5. Software Testing and Test Cases

## 5.1 Testing Strategy

Testing was performed at two levels:

1. **Automated Integration & Database Tests (`tests/test_app.py`):** Executed via Python's built-in `unittest` framework using an isolated temporary SQLite database per test case, covering authentication, authorization boundaries, patient workflows, double-booking prevention, doctor schedule/status workflows, and admin CRUD operations.
2. **Manual End-to-End UI Verification:** Verified rendering, responsive layout, dynamic JavaScript slot fetching, and form feedback across all user portals in a live Flask session.

---

## 5.2 Functional Test Cases

| Test ID | Module | Test Scenario | Input / Action | Expected Result | Status |
|---|---|---|---|---|---|
| **TC-01** | Auth | Patient registration with valid details | Submit `/register` with unique email, valid 10-digit phone, matching 6+ char passwords | Account created with `role='patient'`, password hashed, redirected to `/login` | Pass |
| **TC-02** | Auth | Duplicate email registration | Register using an already registered email address | HTTP 409 error flash: `"An account with this email address already exists."` | Pass |
| **TC-03** | Auth | Invalid login credentials | Submit `/login` with wrong password | HTTP 401 error flash, session remains unauthenticated | Pass |
| **TC-04** | Security | Role-based access restriction | Patient visits `/admin/dashboard` or `/doctor/dashboard` | Access denied flash and redirect to patient portal | Pass |
| **TC-05** | Patient | Filter doctors by specialization | Open `/doctors?specialization=Cardiology` | Only active Cardiology doctors are displayed | Pass |
| **TC-06** | Patient | Dynamic slot availability API | Request `/api/doctors/<id>/slots?date=<valid_date>` | Returns JSON list of slots for that weekday with `booked` boolean flags | Pass |
| **TC-07** | Patient | Book valid available appointment | Select open slot on future date, enter reason, submit `/book/<id>` | Appointment inserted with `status='Pending'`, visible in `/patient/appointments` | Pass |
| **TC-08** | Booking Integrity | Prevent duplicate slot booking | Second patient attempts to book the exact same doctor, date, and slot | Blocked with conflict message; database enforces `idx_unique_active_booking` | Pass |
| **TC-09** | Patient | Cancel appointment & free slot | Patient cancels own `Pending` appointment; another patient books that slot | Original status becomes `'Cancelled'`; slot becomes bookable again | Pass |
| **TC-10** | Doctor | Update appointment status & notes | Doctor sets appointment to `'Confirmed'` with note on `/doctor/dashboard` | Status and notes persisted and visible to patient | Pass |
| **TC-11** | Doctor | Add, toggle, and delete availability | Doctor adds non-overlapping slot, pauses it, re-enables it, and deletes it | Overlapping slot rejected (409); valid CRUD operations reflected immediately | Pass |
| **TC-12** | Admin | Add, edit, and remove doctor | Admin creates a new doctor, edits specialization/fee, then removes doctor | Doctor added to directory, updated cleanly, and cascade-deleted on removal | Pass |
| **TC-13** | Admin | View dashboard statistics & patients | Admin opens `/admin/dashboard` | Accurate doctor, patient, today, and status-breakdown counts displayed | Pass |
