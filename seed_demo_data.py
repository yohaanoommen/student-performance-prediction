"""Seed (or re-seed) the synthetic demonstration students.

    python seed_demo_data.py          # add demo students if none exist
    python seed_demo_data.py --reset  # replace ONLY demo students (DEMO-xxx)

Registered student accounts, their records and the teacher account are never touched.
"""

import sys

from src import auth
from src.database import backup_database
from src.demo_data import seed_demo_data


def main():
    reset = "--reset" in sys.argv[1:]
    auth.initialize_auth_database()
    if reset:
        backup = backup_database(label="pre_demo_reset")
        if backup:
            print(f"Backup saved to {backup}")
    added = seed_demo_data(reset=reset)
    print(f"Added {added} demo students." if added else "Demo students already present; nothing changed.")


if __name__ == "__main__":
    main()
