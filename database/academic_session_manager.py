import sqlite3
import uuid

from datetime import datetime, timezone

from database.db_manager import get_connection


def initialize_academic_session_tables():

    conn = get_connection()

    try:

        conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS academic_sessions (

                academic_session_id TEXT PRIMARY KEY,

                engine_session_id TEXT UNIQUE,

                classroom_id INTEGER NOT NULL,

                subject_id INTEGER NOT NULL,

                teacher_id INTEGER NOT NULL,

                started_at TEXT NOT NULL,

                ended_at TEXT,

                status TEXT NOT NULL DEFAULT 'starting',

                FOREIGN KEY(classroom_id)
                    REFERENCES classrooms(classroom_id),

                FOREIGN KEY(subject_id)
                    REFERENCES subjects(subject_id),

                FOREIGN KEY(teacher_id)
                    REFERENCES users(user_id)
            );


            CREATE TABLE IF NOT EXISTS academic_session_students (

                academic_session_id TEXT NOT NULL,

                student_id INTEGER NOT NULL,

                attendance_status TEXT NOT NULL
                    DEFAULT 'Pending Review',

                PRIMARY KEY(
                    academic_session_id,
                    student_id
                ),

                FOREIGN KEY(academic_session_id)
                    REFERENCES academic_sessions(
                        academic_session_id
                    ),

                FOREIGN KEY(student_id)
                    REFERENCES students(student_id)
            );
            """
        )

        conn.commit()

        print("Academic session tables initialized")

    finally:

        conn.close()


# ==========================================
# CREATE ACADEMIC SESSION
# ==========================================

def create_academic_session(
    classroom_id,
    subject_id,
    teacher_id
):

    conn = get_connection()

    conn.row_factory = sqlite3.Row

    try:

        conn.execute("BEGIN IMMEDIATE")

        classroom = conn.execute(
            """
            SELECT *
            FROM classrooms
            WHERE classroom_id = ?
              AND teacher_id = ?
            """,
            (classroom_id, teacher_id)
        ).fetchone()

        if not classroom:

            raise ValueError(
                "Classroom not found"
            )

        subject = conn.execute(
            """
            SELECT s.*
            FROM subjects s

            JOIN classroom_subjects cs
                ON cs.subject_id = s.subject_id

            WHERE cs.classroom_id = ?
              AND s.subject_id = ?
              AND s.teacher_id = ?
            """,
            (
                classroom_id,
                subject_id,
                teacher_id
            )
        ).fetchone()

        if not subject:

            raise ValueError(
                "Subject is not assigned to this classroom"
            )


        students = conn.execute(
            """
            SELECT student_id
            FROM classroom_students
            WHERE classroom_id = ?
            """,
            (classroom_id,)
        ).fetchall()

        if not students:

            raise ValueError(
                "No students assigned to this classroom"
            )


        academic_session_id = uuid.uuid4().hex

        started_at = datetime.now(
            timezone.utc
        ).isoformat()


        conn.execute(
            """
            INSERT INTO academic_sessions (
                academic_session_id,
                classroom_id,
                subject_id,
                teacher_id,
                started_at,
                status
            )
            VALUES (?, ?, ?, ?, ?, 'starting')
            """,
            (
                academic_session_id,
                classroom_id,
                subject_id,
                teacher_id,
                started_at
            )
        )


        conn.executemany(
            """
            INSERT INTO academic_session_students (
                academic_session_id,
                student_id
            )
            VALUES (?, ?)
            """,
            [
                (
                    academic_session_id,
                    student["student_id"]
                )
                for student in students
            ]
        )

        conn.commit()

        return {

            "academic_session_id":
                academic_session_id,

            "classroom_id":
                classroom_id,

            "classroom_name":
                classroom["classroom_name"],

            "subject_id":
                subject_id,

            "subject_name":
                subject["subject_name"],

            "teacher_id":
                teacher_id,

            "student_ids": [

                student["student_id"]

                for student in students
            ]
        }

    except Exception:

        conn.rollback()

        raise

    finally:

        conn.close()


# ==========================================
# LINK EXISTING AI ENGINE SESSION
# ==========================================

def link_engine_session(
    academic_session_id,
    engine_session_id
):

    conn = get_connection()

    try:

        cursor = conn.execute(
            """
            UPDATE academic_sessions

            SET engine_session_id = ?,
                status = 'running'

            WHERE academic_session_id = ?
              AND status = 'starting'
            """,
            (
                engine_session_id,
                academic_session_id
            )
        )

        if cursor.rowcount != 1:

            raise ValueError(
                "Unable to link academic session"
            )

        conn.commit()

    finally:

        conn.close()


# ==========================================
# GET ASSIGNED STUDENT IDS
# ==========================================

def get_session_student_ids(
    academic_session_id
):

    conn = get_connection()

    try:

        rows = conn.execute(
            """
            SELECT student_id
            FROM academic_session_students
            WHERE academic_session_id = ?
            """,
            (academic_session_id,)
        ).fetchall()

        return {
            int(row[0])
            for row in rows
        }

    finally:

        conn.close()


# ==========================================
# COMPLETE ACADEMIC SESSION
# ==========================================

def finish_academic_session(
    academic_session_id,
    failed=False
):

    conn = get_connection()

    try:

        conn.execute("BEGIN IMMEDIATE")

        ended_at = datetime.now(
            timezone.utc
        ).isoformat()

        status = (
            "failed"
            if failed
            else "pending_review"
        )

        conn.execute(
            """
            UPDATE academic_sessions

            SET ended_at = ?,
                status = ?

            WHERE academic_session_id = ?
              AND status IN ('starting', 'running')
            """,
            (
                ended_at,
                status,
                academic_session_id
            )
        )

        conn.commit()

    except Exception:

        conn.rollback()

        raise

    finally:

        conn.close()