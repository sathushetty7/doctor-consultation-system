import sqlite3
from datetime import date, timedelta
from flask import current_app, g
from werkzeug.security import generate_password_hash


DAYS_OF_WEEK = [
    "Monday",
    "Tuesday",
    "Wednesday",
    "Thursday",
    "Friday",
    "Saturday",
    "Sunday",
]

SPECIALIZATIONS = [
    "Cardiology",
    "Dermatology",
    "General Medicine",
    "Neurology",
    "Orthopedics",
    "Pediatrics",
]

APPOINTMENT_STATUSES = ["Pending", "Confirmed", "Completed", "Cancelled"]


def get_db():
    """Return a per-request SQLite connection with foreign keys enabled."""
    if "db" not in g:
        conn = sqlite3.connect(current_app.config["DATABASE_PATH"])
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON;")
        g.db = conn
    return g.db


def close_db(exception=None):
    """Close the per-request database connection if present."""
    db = g.pop("db", None)
    if db is not None:
        db.close()


def create_tables(conn):
    """Create relational schema tables, constraints, and indexes."""
    conn.executescript(
        """
        PRAGMA foreign_keys = ON;

        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            full_name TEXT NOT NULL,
            email TEXT NOT NULL UNIQUE,
            phone TEXT NOT NULL,
            password_hash TEXT NOT NULL,
            role TEXT NOT NULL CHECK(role IN ('patient', 'doctor', 'admin')),
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );

        CREATE TABLE IF NOT EXISTS doctors (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL UNIQUE,
            specialization TEXT NOT NULL,
            qualification TEXT NOT NULL,
            experience_years INTEGER NOT NULL CHECK(experience_years >= 0),
            consultation_fee INTEGER NOT NULL DEFAULT 500 CHECK(consultation_fee >= 0),
            bio TEXT DEFAULT '',
            is_active INTEGER NOT NULL DEFAULT 1 CHECK(is_active IN (0, 1)),
            FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
        );

        CREATE TABLE IF NOT EXISTS availability (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            doctor_id INTEGER NOT NULL,
            day_of_week TEXT NOT NULL CHECK(
                day_of_week IN (
                    'Monday', 'Tuesday', 'Wednesday', 'Thursday',
                    'Friday', 'Saturday', 'Sunday'
                )
            ),
            start_time TEXT NOT NULL,
            end_time TEXT NOT NULL,
            is_available INTEGER NOT NULL DEFAULT 1 CHECK(is_available IN (0, 1)),
            FOREIGN KEY (doctor_id) REFERENCES doctors(id) ON DELETE CASCADE,
            UNIQUE(doctor_id, day_of_week, start_time, end_time)
        );

        CREATE TABLE IF NOT EXISTS appointments (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            patient_id INTEGER NOT NULL,
            doctor_id INTEGER NOT NULL,
            availability_id INTEGER,
            appointment_date TEXT NOT NULL,
            time_slot TEXT NOT NULL,
            reason TEXT NOT NULL,
            status TEXT NOT NULL DEFAULT 'Pending' CHECK(
                status IN ('Pending', 'Confirmed', 'Completed', 'Cancelled')
            ),
            doctor_notes TEXT DEFAULT '',
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (patient_id) REFERENCES users(id) ON DELETE CASCADE,
            FOREIGN KEY (doctor_id) REFERENCES doctors(id) ON DELETE CASCADE,
            FOREIGN KEY (availability_id) REFERENCES availability(id) ON DELETE SET NULL
        );

        CREATE UNIQUE INDEX IF NOT EXISTS idx_unique_active_booking
        ON appointments(doctor_id, appointment_date, time_slot)
        WHERE status != 'Cancelled';
        """
    )
    conn.commit()


def seed_sample_data(conn):
    """Populate realistic fictional sample users, doctors, availability, and appointments."""
    existing_users = conn.execute("SELECT COUNT(*) FROM users").fetchone()[0]
    if existing_users > 0:
        return

    # 1. Admin account
    conn.execute(
        """
        INSERT INTO users (full_name, email, phone, password_hash, role)
        VALUES (?, ?, ?, ?, 'admin')
        """,
        (
            "System Administrator",
            "admin@carebook.local",
            "9800000001",
            generate_password_hash("Admin@123"),
        ),
    )

    # 2. Sample Patients
    patients_data = [
        ("Aarav Sharma", "aarav.sharma@example.com", "9845011122", "Patient@123"),
        ("Priya Nair", "priya.nair@example.com", "9845022233", "Patient@123"),
        ("Rohan Kulkarni", "rohan.kulkarni@example.com", "9845033344", "Patient@123"),
    ]
    patient_ids = []
    for name, email, phone, pwd in patients_data:
        cur = conn.execute(
            """
            INSERT INTO users (full_name, email, phone, password_hash, role)
            VALUES (?, ?, ?, ?, 'patient')
            """,
            (name, email, phone, generate_password_hash(pwd)),
        )
        patient_ids.append(cur.lastrowid)

    # 3. Sample Doctors
    doctors_data = [
        {
            "full_name": "Dr. Ananya Rao",
            "email": "ananya.rao@carebook.local",
            "phone": "9845100101",
            "password": "Doctor@123",
            "specialization": "Cardiology",
            "qualification": "MBBS, MD, DM (Cardiology)",
            "experience_years": 12,
            "consultation_fee": 700,
            "bio": "Senior cardiologist specializing in preventive heart care, hypertension, and ECG evaluation.",
            "days": ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday"],
            "slots": [
                ("09:30", "10:00"),
                ("10:00", "10:30"),
                ("10:30", "11:00"),
                ("11:30", "12:00"),
                ("16:00", "16:30"),
                ("16:30", "17:00"),
            ],
        },
        {
            "full_name": "Dr. Vikram Deshmukh",
            "email": "vikram.deshmukh@carebook.local",
            "phone": "9845100102",
            "password": "Doctor@123",
            "specialization": "Orthopedics",
            "qualification": "MBBS, MS (Orthopedics)",
            "experience_years": 10,
            "consultation_fee": 600,
            "bio": "Orthopedic consultant focused on sports injuries, joint pain management, and fracture care.",
            "days": ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday"],
            "slots": [
                ("10:00", "10:30"),
                ("10:30", "11:00"),
                ("11:00", "11:30"),
                ("15:00", "15:30"),
                ("15:30", "16:00"),
            ],
        },
        {
            "full_name": "Dr. Meera Iyer",
            "email": "meera.iyer@carebook.local",
            "phone": "9845100103",
            "password": "Doctor@123",
            "specialization": "Dermatology",
            "qualification": "MBBS, MD (Dermatology)",
            "experience_years": 8,
            "consultation_fee": 550,
            "bio": "Clinical dermatologist treating acne, eczema, skin allergies, and hair disorders.",
            "days": ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday"],
            "slots": [
                ("09:00", "09:30"),
                ("09:30", "10:00"),
                ("11:00", "11:30"),
                ("14:30", "15:00"),
                ("15:00", "15:30"),
            ],
        },
        {
            "full_name": "Dr. Karthik Menon",
            "email": "karthik.menon@carebook.local",
            "phone": "9845100104",
            "password": "Doctor@123",
            "specialization": "Pediatrics",
            "qualification": "MBBS, MD (Pediatrics)",
            "experience_years": 11,
            "consultation_fee": 500,
            "bio": "Pediatrician dedicated to child wellness, immunization guidance, and adolescent health.",
            "days": ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"],
            "slots": [
                ("09:00", "09:30"),
                ("09:30", "10:00"),
                ("10:30", "11:00"),
                ("17:00", "17:30"),
                ("17:30", "18:00"),
            ],
        },
        {
            "full_name": "Dr. Sneha Joshi",
            "email": "sneha.joshi@carebook.local",
            "phone": "9845100105",
            "password": "Doctor@123",
            "specialization": "General Medicine",
            "qualification": "MBBS, MD (Internal Medicine)",
            "experience_years": 9,
            "consultation_fee": 400,
            "bio": "General physician providing comprehensive primary care, diabetes management, and fever workups.",
            "days": ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"],
            "slots": [
                ("09:00", "09:30"),
                ("10:00", "10:30"),
                ("11:00", "11:30"),
                ("16:00", "16:30"),
                ("17:00", "17:30"),
            ],
        },
        {
            "full_name": "Dr. Arjun Verma",
            "email": "arjun.verma@carebook.local",
            "phone": "9845100106",
            "password": "Doctor@123",
            "specialization": "Neurology",
            "qualification": "MBBS, MD, DM (Neurology)",
            "experience_years": 14,
            "consultation_fee": 800,
            "bio": "Neurologist experienced in migraine treatment, nerve disorders, and stroke follow-up.",
            "days": ["Monday", "Wednesday", "Friday", "Saturday"],
            "slots": [
                ("10:00", "10:30"),
                ("10:30", "11:00"),
                ("12:00", "12:30"),
                ("15:30", "16:00"),
            ],
        },
    ]

    doctor_ids = []
    for doc in doctors_data:
        u_cur = conn.execute(
            """
            INSERT INTO users (full_name, email, phone, password_hash, role)
            VALUES (?, ?, ?, ?, 'doctor')
            """,
            (
                doc["full_name"],
                doc["email"],
                doc["phone"],
                generate_password_hash(doc["password"]),
            ),
        )
        user_id = u_cur.lastrowid

        d_cur = conn.execute(
            """
            INSERT INTO doctors (
                user_id, specialization, qualification,
                experience_years, consultation_fee, bio, is_active
            )
            VALUES (?, ?, ?, ?, ?, ?, 1)
            """,
            (
                user_id,
                doc["specialization"],
                doc["qualification"],
                doc["experience_years"],
                doc["consultation_fee"],
                doc["bio"],
            ),
        )
        doctor_id = d_cur.lastrowid
        doctor_ids.append(doctor_id)

        for day in doc["days"]:
            for start_t, end_t in doc["slots"]:
                conn.execute(
                    """
                    INSERT INTO availability (doctor_id, day_of_week, start_time, end_time, is_available)
                    VALUES (?, ?, ?, ?, 1)
                    """,
                    (doctor_id, day, start_t, end_t),
                )

    # 4. Sample Appointments (relative to current date so demo looks current)
    today = date.today()

    def find_slot_for_doctor(doc_id, start_offset, slot_index=0):
        step = 1 if start_offset >= 0 else -1
        for i in range(0, 14):
            target_date = today + timedelta(days=start_offset + (i * step))
            day_name = target_date.strftime("%A")
            rows = conn.execute(
                """
                SELECT id, start_time, end_time
                FROM availability
                WHERE doctor_id = ? AND day_of_week = ? AND is_available = 1
                ORDER BY start_time
                """,
                (doc_id, day_name),
            ).fetchall()
            if rows:
                row = rows[min(slot_index, len(rows) - 1)]
                return target_date, row["id"], f"{row['start_time']} - {row['end_time']}"
        return today + timedelta(days=start_offset), None, "10:00 - 10:30"

    sample_appointments = [
        (
            patient_ids[0],
            doctor_ids[0],
            1,
            0,
            "Routine blood pressure checkup and chest discomfort follow-up.",
            "Confirmed",
            "Please bring previous ECG report.",
        ),
        (
            patient_ids[1],
            doctor_ids[4],
            1,
            1,
            "Persistent mild fever and throat irritation for 3 days.",
            "Pending",
            "",
        ),
        (
            patient_ids[2],
            doctor_ids[1],
            2,
            0,
            "Right knee stiffness after morning running.",
            "Confirmed",
            "Avoid strenuous exercise before visit.",
        ),
        (
            patient_ids[0],
            doctor_ids[2],
            -5,
            0,
            "Seasonal skin rash and dryness consultation.",
            "Completed",
            "Prescribed mild moisturizer and antihistamine.",
        ),
        (
            patient_ids[1],
            doctor_ids[3],
            2,
            1,
            "Annual pediatric health checkup and vaccination schedule review.",
            "Cancelled",
            "",
        ),
    ]

    for pat_id, doc_id, offset_days, slot_idx, reason, status, notes in sample_appointments:
        appt_date, avail_id, slot_str = find_slot_for_doctor(
            doc_id, offset_days, slot_idx
        )
        conn.execute(
            """
            INSERT INTO appointments (
                patient_id, doctor_id, availability_id,
                appointment_date, time_slot, reason, status, doctor_notes
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                pat_id,
                doc_id,
                avail_id,
                appt_date.isoformat(),
                slot_str,
                reason,
                status,
                notes,
            ),
        )

    conn.commit()


def init_db(app):
    """Initialize database schema and seed sample data on app startup."""
    app.teardown_appcontext(close_db)
    with app.app_context():
        db = get_db()
        create_tables(db)
        seed_sample_data(db)
