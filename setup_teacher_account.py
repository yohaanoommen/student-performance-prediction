"""Initialize the one local teacher account for the EduPredict demonstration."""

import os

from src.auth import (
    AUTH_DB_PATH,
    AuthenticationStoreError,
    create_teacher_account_if_missing,
    ensure_session_key,
    initialize_auth_database,
)


def main():
    username = os.environ.get("EDUPREDICT_TEACHER_USERNAME")
    password = os.environ.get("EDUPREDICT_TEACHER_PASSWORD")
    if not username or not password:
        raise SystemExit(
            "Set EDUPREDICT_TEACHER_USERNAME and EDUPREDICT_TEACHER_PASSWORD "
            "in your local environment before running this setup."
        )

    try:
        initialize_auth_database()
        ensure_session_key()
        created = create_teacher_account_if_missing(username, password)
    except (AuthenticationStoreError, OSError, ValueError) as error:
        raise SystemExit(f"Teacher account setup failed: {error}") from error

    if created:
        print(f"Teacher account initialized in {AUTH_DB_PATH}.")
    else:
        print("Teacher account already initialized; no accounts or passwords were changed.")


if __name__ == "__main__":
    main()
