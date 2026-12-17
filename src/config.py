"""Central configuration for EduPredict AI (single class, one teacher, many students)."""

import os
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = PROJECT_ROOT / "data"
# EDUPREDICT_DB_PATH lets you point the app at a different SQLite file (e.g. for testing).
DB_PATH = Path(os.environ.get("EDUPREDICT_DB_PATH", DATA_DIR / "users.db")).expanduser().resolve()
BACKUP_DIR = DATA_DIR / "backups"
MODEL_PATH = PROJECT_ROOT / "models" / "student_model.pkl"

APP_NAME = "EduPredict AI"
APP_TAGLINE = "Predict Performance. Identify Risk. Empower Success."
CLASS_NAME = "B.Tech CSE — Semester 4"

# Edit this list to change the subjects offered to the class.
SUBJECTS = [
    "Mathematics",
    "Python Programming",
    "Data Structures",
    "Database Management Systems",
    "Computer Networks",
]

# Short labels used on chart axes.
SUBJECT_SHORT = {
    "Mathematics": "Maths",
    "Python Programming": "Python",
    "Data Structures": "Data Struct.",
    "Database Management Systems": "DBMS",
    "Computer Networks": "Networks",
}

# Input ranges (used by forms, validation and demo data).
INPUT_LIMITS = {
    "attendance": (0.0, 100.0),
    "study_hours": (0.0, 12.0),
    "previous_marks": (0.0, 100.0),
    "assignment_score": (0.0, 100.0),
}

# Thresholds — used consistently everywhere.
PERFORMANCE_LOW_BELOW = 40.0      # Low < 40
PERFORMANCE_HIGH_FROM = 70.0      # High >= 70, Average otherwise
RISK_HIGH_BELOW = 40.0            # High Risk < 40
RISK_LOW_FROM = 60.0              # Low Risk >= 60, Moderate otherwise

RISK_ORDER = ["High Risk", "Moderate Risk", "Low Risk"]
PERFORMANCE_ORDER = ["Low", "Average", "High"]

DEMO_STUDENT_COUNT = 36
DEMO_SEED = 2026
DEMO_ID_PREFIX = "DEMO-"
