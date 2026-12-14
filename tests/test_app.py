import os
import tempfile
import unittest
from datetime import date, timedelta

from app import create_app
from db import get_db


class DoctorConsultationSystemTests(unittest.TestCase):
    def setUp(self):
        self.db_fd, self.db_path = tempfile.mkstemp(suffix=".db")
        self.app = create_app(
            {
                "TESTING": True,
                "DATABASE_PATH": self.db_path,
                "SECRET_KEY": "test-secret-key",
            }
        )
        self.client = self.app.test_client()

    def tearDown(self):
        os.close(self.db_fd)
        if os.path.exists(self.db_path):
            os.remove(self.db_path)

    def login(self, email, password):
        return self.client.post(
            "/login",
            data={"email": email, "password": password},
            follow_redirects=True,
        )

    def logout(self):
        return self.client.post("/logout", follow_redirects=True)

    def find_bookable_date_and_slot(self, doctor_id, start_offset=3):
        """Find a future date and unbooked slot for a seeded doctor."""
        for offset in range(start_offset, start_offset + 14):
            target = (date.today() + timedelta(days=offset)).isoformat()
            resp = self.client.get(f"/api/doctors/{doctor_id}/slots?date={target}")
            if resp.status_code == 200:
                payload = resp.get_json()
                open_slots = [s for s in payload["slots"] if not s["booked"]]
                if open_slots:
                    return target, open_slots[0]["time_slot"]
        self.fail("No open slots found in next 14 days")

    def test_seed_data_and_hashed_passwords(self):
        with self.app.app_context():
            db = get_db()
            users = db.execute("SELECT email, password_hash, role FROM users").fetchall()
            self.assertGreaterEqual(len(users), 10)
            for user in users:
                self.assertNotIn("123", user["password_hash"])
                self.assertTrue(len(user["password_hash"]) > 20)

    def test_patient_registration_and_duplicate_email(self):
        resp = self.client.post(
            "/register",
            data={
                "full_name": "Kiran Rao",
                "email": "kiran.rao@example.com",
                "phone": "9876543210",
                "password": "Password123",
                "confirm_password": "Password123",
            },
            follow_redirects=True,
        )
        self.assertEqual(resp.status_code, 200)
        self.assertIn(b"Registration successful", resp.data)

        # Duplicate email rejected
        dup_resp = self.client.post(
            "/register",
            data={
                "full_name": "Kiran Duplicate",
                "email": "kiran.rao@example.com",
                "phone": "9876543211",
                "password": "Password123",
                "confirm_password": "Password123",
            },
        )
        self.assertEqual(dup_resp.status_code, 409)
        self.assertIn(b"already exists", dup_resp.data)

        # Invalid login rejected
        bad_login = self.client.post(
            "/login",
            data={"email": "kiran.rao@example.com", "password": "WrongPassword"},
        )
        self.assertEqual(bad_login.status_code, 401)
        self.assertIn(b"Invalid email or password", bad_login.data)

    def test_role_based_access_control(self):
        # Unauthenticated redirect to login
        resp = self.client.get("/patient/appointments")
        self.assertEqual(resp.status_code, 302)
        self.assertIn("/login", resp.headers["Location"])

        # Patient blocked from admin and doctor dashboards
        self.login("aarav.sharma@example.com", "Patient@123")
        admin_resp = self.client.get("/admin/dashboard", follow_redirects=True)
        self.assertIn(b"You do not have permission", admin_resp.data)

        doc_resp = self.client.get("/doctor/dashboard", follow_redirects=True)
        self.assertIn(b"You do not have permission", doc_resp.data)

    def test_filter_doctors_and_slots_api(self):
        resp = self.client.get("/doctors?specialization=Cardiology")
        self.assertEqual(resp.status_code, 200)
        self.assertIn(b"Dr. Ananya Rao", resp.data)
        self.assertNotIn(b"Dr. Vikram Deshmukh", resp.data)

        past_date = (date.today() - timedelta(days=1)).isoformat()
        past_resp = self.client.get(f"/api/doctors/1/slots?date={past_date}")
        self.assertEqual(past_resp.status_code, 400)

    def test_booking_duplicate_prevention_and_cancellation_frees_slot(self):
        target_date, slot_label = self.find_bookable_date_and_slot(doctor_id=1)

        # Patient 1 books the slot
        self.login("aarav.sharma@example.com", "Patient@123")
        book_resp = self.client.post(
            "/book/1",
            data={
                "appointment_date": target_date,
                "time_slot": slot_label,
                "reason": "Routine cardiac consultation",
            },
            follow_redirects=True,
        )
        self.assertEqual(book_resp.status_code, 200)
        self.assertIn(b"Appointment booked with Dr. Ananya Rao", book_resp.data)
        self.logout()

        # Patient 2 attempts to book the exact same doctor, date, and slot
        self.login("priya.nair@example.com", "Patient@123")
        dup_book = self.client.post(
            "/book/1",
            data={
                "appointment_date": target_date,
                "time_slot": slot_label,
                "reason": "Second booking conflict test",
            },
        )
        self.assertEqual(dup_book.status_code, 400)
        self.assertIn(b"already been booked", dup_book.data)

        # Patient 2 cannot cancel Patient 1's appointment
        with self.app.app_context():
            db = get_db()
            appt_row = db.execute(
                """
                SELECT id FROM appointments
                WHERE doctor_id = 1 AND appointment_date = ? AND time_slot = ? AND status != 'Cancelled'
                """,
                (target_date, slot_label),
            ).fetchone()
            self.assertIsNotNone(appt_row)
            appt_id = appt_row["id"]

        unauth_cancel = self.client.post(f"/patient/appointments/{appt_id}/cancel")
        self.assertEqual(unauth_cancel.status_code, 404)
        self.logout()

        # Patient 1 cancels their appointment
        self.login("aarav.sharma@example.com", "Patient@123")
        cancel_resp = self.client.post(
            f"/patient/appointments/{appt_id}/cancel",
            follow_redirects=True,
        )
        self.assertEqual(cancel_resp.status_code, 200)
        self.assertIn(b"Appointment cancelled successfully", cancel_resp.data)
        self.logout()

        # Now Patient 2 can book that freed slot
        self.login("priya.nair@example.com", "Patient@123")
        rebook_resp = self.client.post(
            "/book/1",
            data={
                "appointment_date": target_date,
                "time_slot": slot_label,
                "reason": "Rebooking newly freed slot",
            },
            follow_redirects=True,
        )
        self.assertEqual(rebook_resp.status_code, 200)
        self.assertIn(b"Appointment booked with Dr. Ananya Rao", rebook_resp.data)

    def test_doctor_dashboard_status_update_and_availability_crud(self):
        self.login("ananya.rao@carebook.local", "Doctor@123")
        dash = self.client.get("/doctor/dashboard")
        self.assertEqual(dash.status_code, 200)
        self.assertIn(b"Dr. Ananya Rao", dash.data)

        # Add a non-overlapping slot on Sunday
        add_resp = self.client.post(
            "/doctor/availability/add",
            data={
                "day_of_week": "Sunday",
                "start_time": "10:00",
                "end_time": "10:30",
            },
            follow_redirects=True,
        )
        self.assertEqual(add_resp.status_code, 200)
        self.assertIn(b"Added availability slot 10:00 - 10:30 on Sunday", add_resp.data)

        # Overlapping slot rejected
        overlap_resp = self.client.post(
            "/doctor/availability/add",
            data={
                "day_of_week": "Sunday",
                "start_time": "10:15",
                "end_time": "10:45",
            },
        )
        self.assertEqual(overlap_resp.status_code, 409)

        with self.app.app_context():
            db = get_db()
            slot = db.execute(
                "SELECT id FROM availability WHERE doctor_id = 1 AND day_of_week = 'Sunday' AND start_time = '10:00'"
            ).fetchone()
            slot_id = slot["id"]
            appt = db.execute(
                "SELECT id FROM appointments WHERE doctor_id = 1 LIMIT 1"
            ).fetchone()
            appt_id = appt["id"]

        # Toggle & delete availability slot
        toggle_resp = self.client.post(
            f"/doctor/availability/{slot_id}/toggle", follow_redirects=True
        )
        self.assertEqual(toggle_resp.status_code, 200)
        self.assertIn(b"marked as unavailable", toggle_resp.data)

        del_resp = self.client.post(
            f"/doctor/availability/{slot_id}/delete", follow_redirects=True
        )
        self.assertEqual(del_resp.status_code, 200)
        self.assertIn(b"Availability slot removed", del_resp.data)

        # Update appointment status & notes
        upd_resp = self.client.post(
            f"/doctor/appointments/{appt_id}/status",
            data={
                "status": "Completed",
                "doctor_notes": "Vitals normal, continue prescribed medication.",
            },
            follow_redirects=True,
        )
        self.assertEqual(upd_resp.status_code, 200)
        self.assertIn(b"updated to Completed", upd_resp.data)

    def test_admin_doctor_crud_and_appointment_management(self):
        self.login("admin@carebook.local", "Admin@123")
        dash = self.client.get("/admin/dashboard")
        self.assertEqual(dash.status_code, 200)
        self.assertIn(b"Administrator Dashboard", dash.data)

        # Add new doctor
        add_doc = self.client.post(
            "/admin/doctors/add",
            data={
                "full_name": "Dr. Neha Kapoor",
                "email": "neha.kapoor@carebook.local",
                "phone": "9845100199",
                "password": "Doctor@123",
                "specialization": "ENT",
                "qualification": "MBBS, MS (ENT)",
                "experience_years": "7",
                "consultation_fee": "550",
                "bio": "ENT specialist.",
                "default_schedule": "on",
            },
            follow_redirects=True,
        )
        self.assertEqual(add_doc.status_code, 200)
        self.assertIn(b"Dr. Neha Kapoor added successfully", add_doc.data)

        with self.app.app_context():
            db = get_db()
            doc = db.execute(
                """
                SELECT d.id, d.specialization FROM doctors d
                JOIN users u ON d.user_id = u.id
                WHERE u.email = 'neha.kapoor@carebook.local'
                """
            ).fetchone()
            self.assertIsNotNone(doc)
            doc_id = doc["id"]

        # Edit doctor
        edit_doc = self.client.post(
            f"/admin/doctors/{doc_id}/edit",
            data={
                "full_name": "Dr. Neha Kapoor",
                "email": "neha.kapoor@carebook.local",
                "phone": "9845100199",
                "specialization": "ENT & Head Surgery",
                "qualification": "MBBS, MS (ENT)",
                "experience_years": "8",
                "consultation_fee": "650",
                "bio": "Updated bio.",
                "is_active": "1",
            },
            follow_redirects=True,
        )
        self.assertEqual(edit_doc.status_code, 200)
        self.assertIn(b"Updated profile for Dr. Neha Kapoor", edit_doc.data)

        # Admin updates an appointment status
        admin_appt = self.client.post(
            "/admin/appointments/2/status",
            data={"status": "Confirmed"},
            follow_redirects=True,
        )
        self.assertEqual(admin_appt.status_code, 200)
        self.assertIn(b"updated to Confirmed", admin_appt.data)

        # Remove doctor
        del_doc = self.client.post(
            f"/admin/doctors/{doc_id}/delete", follow_redirects=True
        )
        self.assertEqual(del_doc.status_code, 200)
        self.assertIn(b"Removed Dr. Neha Kapoor", del_doc.data)

    def test_csrf_protection_blocks_missing_token(self):
        csrf_app = create_app(
            {
                "TESTING": True,
                "ENFORCE_CSRF_IN_TESTS": True,
                "DATABASE_PATH": self.db_path,
                "SECRET_KEY": "test-secret-key",
            }
        )
        csrf_client = csrf_app.test_client()
        resp = csrf_client.post(
            "/login",
            data={"email": "admin@carebook.local", "password": "Admin@123"},
        )
        self.assertEqual(resp.status_code, 403)


if __name__ == "__main__":
    unittest.main()
