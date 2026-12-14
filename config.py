import os

BASE_DIR = os.path.abspath(os.path.dirname(__file__))


class Config:
    """Application configuration settings."""

    SECRET_KEY = os.environ.get("SECRET_KEY", "sepm-aat2-doctor-consultation-secret-key-43")
    DATABASE_PATH = os.environ.get(
        "DATABASE_PATH", os.path.join(BASE_DIR, "consultation.db")
    )
    TESTING = False
