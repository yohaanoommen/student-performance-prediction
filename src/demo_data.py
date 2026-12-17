"""Deterministic synthetic demonstration students for the teacher dashboard.

All names and numbers are fictional. Inputs are generated from a fixed random seed and
predictions are computed with the real saved model, so charts are stable between runs.
"""

from datetime import datetime
import random

from src import config
from src.analytics import evaluate
from src.database import connect

FIRST_NAMES = [
    "Aarav", "Diya", "Rohan", "Ananya", "Kabir", "Meera", "Arjun", "Ishita", "Vihaan",
    "Saanvi", "Aditya", "Kavya", "Nikhil", "Riya", "Siddharth", "Tara", "Yash", "Nisha",
    "Dev", "Pooja", "Rahul", "Sneha", "Karan", "Aisha", "Varun", "Lakshmi", "Neel",
    "Fatima", "Joel", "Priya", "Samuel", "Hannah", "Irfan", "Gauri", "Manav", "Zoya",
]
LAST_NAMES = [
    "Sharma", "Nair", "Iyer", "Menon", "Reddy", "Kapoor", "Das", "Pillai", "Joshi",
    "Varghese", "Khan", "Mehta", "Thomas", "Rao", "Kulkarni", "Bose", "George", "Singh",
]
# Positive = harder subject (lower marks on average).
SUBJECT_DIFFICULTY = {
    "Mathematics": 7,
    "Python Programming": -4,
    "Data Structures": 5,
    "Database Management Systems": -2,
    "Computer Networks": 2,
}


def _clamp(value, low, high, digits=1):
    return round(max(low, min(high, value)), digits)


def generate_demo_rows(count=config.DEMO_STUDENT_COUNT, seed=config.DEMO_SEED):
    rng = random.Random(seed)
    students = []
    used = set()
    for index in range(count):
        name = f"{FIRST_NAMES[index % len(FIRST_NAMES)]} {rng.choice(LAST_NAMES)}"
        while name in used:
            name = f"{FIRST_NAMES[index % len(FIRST_NAMES)]} {rng.choice(LAST_NAMES)}"
        used.add(name)
        ability = rng.gauss(0, 1)
        habit = rng.gauss(0, 1)  # attendance / study discipline, partly independent
        records = []
        for subject in config.SUBJECTS:
            diff = SUBJECT_DIFFICULTY.get(subject, 0)
            inputs = {
                "attendance": _clamp(80 + 9 * habit + 3 * ability + rng.gauss(0, 5), 35, 100),
                "study_hours": _clamp(2.8 + 0.9 * habit + 0.6 * ability + rng.gauss(0, 0.7), 0, 8),
                "previous_marks": _clamp(60 + 15 * ability - diff + rng.gauss(0, 7), 10, 100),
                "assignment_score": _clamp(68 + 10 * ability + 6 * habit - diff / 2 + rng.gauss(0, 7), 10, 100),
            }
            records.append((subject, inputs, evaluate(inputs)))
        students.append({
            "student_code": f"{config.DEMO_ID_PREFIX}{index + 1:03d}",
            "full_name": name,
            "records": records,
        })
    return students


def seed_demo_data(reset=False):
    """Insert demo students if none exist. reset=True replaces ONLY demo rows."""
    with connect() as connection:
        if reset:
            connection.execute("DELETE FROM students WHERE is_demo = 1")
        existing = connection.execute(
            "SELECT COUNT(*) FROM students WHERE is_demo = 1"
        ).fetchone()[0]
        if existing:
            return 0
        now = datetime.now().isoformat(timespec="seconds")
        for student in generate_demo_rows():
            cursor = connection.execute(
                """INSERT INTO students (student_code, full_name, user_id, is_demo, created_at)
                VALUES (?, ?, NULL, 1, ?)""",
                (student["student_code"], student["full_name"], now),
            )
            for subject, inputs, result in student["records"]:
                connection.execute(
                    """INSERT INTO subject_records (student_id, subject, attendance,
                        study_hours, previous_marks, assignment_score, predicted_marks,
                        performance, risk, updated_at)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                    (cursor.lastrowid, subject, inputs["attendance"], inputs["study_hours"],
                     inputs["previous_marks"], inputs["assignment_score"],
                     result["predicted_marks"], result["performance"], result["risk"], now),
                )
        return len(generate_demo_rows())
