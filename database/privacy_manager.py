from datetime import datetime, timezone

from database.db_manager import get_connection


def initialize_privacy_tables():

    conn = get_connection()

    try:

        conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS biometric_consent (

                student_id INTEGER PRIMARY KEY,

                consent_given INTEGER NOT NULL
                    CHECK(consent_given IN (0, 1)),

                recorded_by INTEGER NOT NULL,

                updated_at TEXT NOT NULL,

                FOREIGN KEY(student_id)
                    REFERENCES students(student_id),

                FOREIGN KEY(recorded_by)
                    REFERENCES users(user_id)
            );
            """
        )

        conn.commit()

    finally:

        conn.close()


def record_consent(
    student_id,
    recorded_by,
    consent_given
):

    conn = get_connection()

    try:

        conn.execute(
            """
            INSERT INTO biometric_consent (
                student_id,
                consent_given,
                recorded_by,
                updated_at
            )
            VALUES (?, ?, ?, ?)

            ON CONFLICT(student_id)

            DO UPDATE SET

                consent_given =
                    excluded.consent_given,

                recorded_by =
                    excluded.recorded_by,

                updated_at =
                    excluded.updated_at
            """,
            (
                student_id,
                int(bool(consent_given)),
                recorded_by,
                datetime.now(timezone.utc).isoformat()
            )
        )

        conn.commit()

    finally:

        conn.close()


def get_consented_students():

    conn = get_connection()

    try:

        rows = conn.execute(
            """
            SELECT student_id
            FROM biometric_consent
            WHERE consent_given = 1
            """
        ).fetchall()

        return {

            int(row[0])

            for row in rows
        }

    finally:

        conn.close()