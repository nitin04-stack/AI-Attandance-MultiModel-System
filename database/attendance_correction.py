import sqlite3

from datetime import datetime, timezone

from database.db_manager import get_connection


def initialize_attendance_audit():

    conn = get_connection()

    try:

        conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS attendance_audit (

                audit_id INTEGER
                    PRIMARY KEY AUTOINCREMENT,

                academic_session_id TEXT NOT NULL,

                student_id INTEGER NOT NULL,

                teacher_id INTEGER NOT NULL,

                old_status TEXT NOT NULL,

                new_status TEXT NOT NULL,

                reason TEXT NOT NULL,

                corrected_at TEXT NOT NULL,

                FOREIGN KEY(academic_session_id)
                    REFERENCES academic_sessions(
                        academic_session_id
                    ),

                FOREIGN KEY(student_id)
                    REFERENCES students(student_id),

                FOREIGN KEY(teacher_id)
                    REFERENCES users(user_id)
            );
            """
        )

        conn.commit()

    finally:

        conn.close()


def correct_attendance(
    session_id,
    student_id,
    teacher_id,
    new_status,
    reason
):

    reason = reason.strip()

    if len(reason) < 5:

        raise ValueError(
            "Enter a valid correction reason"
        )

    if new_status not in ("Present", "Absent"):

        raise ValueError(
            "Invalid attendance status"
        )

    conn = get_connection()

    conn.row_factory = sqlite3.Row

    try:

        conn.execute("BEGIN IMMEDIATE")

        session = conn.execute(
            """
            SELECT *
            FROM academic_sessions
            WHERE academic_session_id = ?
              AND teacher_id = ?
              AND status = 'completed'
            """,
            (session_id, teacher_id)
        ).fetchone()

        if not session:

            raise LookupError(
                "Finalized session not found"
            )

        record = conn.execute(
            """
            SELECT attendance_status
            FROM academic_session_students
            WHERE academic_session_id = ?
              AND student_id = ?
            """,
            (session_id, student_id)
        ).fetchone()

        if not record:

            raise LookupError(
                "Student attendance record not found"
            )

        old_status = record["attendance_status"]

        if old_status not in ("Present", "Absent"):

            raise ValueError(
                "Record is not finalized"
            )

        if old_status == new_status:

            raise ValueError(
                "Attendance status is already unchanged"
            )

        corrected_at = datetime.now(
            timezone.utc
        ).isoformat()

        conn.execute(
            """
            INSERT INTO attendance_audit (
                academic_session_id,
                student_id,
                teacher_id,
                old_status,
                new_status,
                reason,
                corrected_at
            )
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (
                session_id,
                student_id,
                teacher_id,
                old_status,
                new_status,
                reason,
                corrected_at
            )
        )

        conn.execute(
            """
            UPDATE academic_session_students
            SET attendance_status = ?
            WHERE academic_session_id = ?
              AND student_id = ?
            """,
            (
                new_status,
                session_id,
                student_id
            )
        )

        conn.commit()

        return {

            "message":
                "Attendance corrected successfully",

            "old_status":
                old_status,

            "new_status":
                new_status
        }

    except Exception:

        conn.rollback()

        raise

    finally:

        conn.close()


def get_audit_history(
    teacher_id,
    session_id
):

    conn = get_connection()

    conn.row_factory = sqlite3.Row

    try:

        rows = conn.execute(
            """
            SELECT
                aa.*,
                s.name,
                s.roll_no

            FROM attendance_audit aa

            JOIN students s
              ON s.student_id = aa.student_id

            WHERE aa.teacher_id = ?
              AND aa.academic_session_id = ?

            ORDER BY aa.audit_id DESC
            """,
            (teacher_id, session_id)
        ).fetchall()

        return [
            dict(row)
            for row in rows
        ]

    finally:

        conn.close()