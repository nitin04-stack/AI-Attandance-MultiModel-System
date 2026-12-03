import sqlite3

from contextlib import contextmanager

from database.db_manager import get_connection


@contextmanager
def review_connection():

    conn = get_connection()

    conn.row_factory = sqlite3.Row

    try:

        yield conn

        conn.commit()

    except Exception:

        conn.rollback()

        raise

    finally:

        conn.close()


# ==========================================
# GET TEACHER SESSIONS
# ==========================================

def get_review_sessions(teacher_id):

    with review_connection() as conn:

        rows = conn.execute(
            """
            SELECT
                a.*,
                c.classroom_name,
                s.subject_name,
                s.subject_code,

                (
                    SELECT COUNT(*)
                    FROM academic_session_students ast
                    WHERE ast.academic_session_id =
                          a.academic_session_id
                ) AS total_students

            FROM academic_sessions a

            JOIN classrooms c
                ON c.classroom_id = a.classroom_id

            JOIN subjects s
                ON s.subject_id = a.subject_id

            WHERE a.teacher_id = ?
              AND a.status IN (
                  'pending_review',
                  'completed'
              )

            ORDER BY a.started_at DESC
            """,
            (teacher_id,)
        ).fetchall()

        return [dict(row) for row in rows]


# ==========================================
# CHECK SESSION OWNERSHIP
# ==========================================

def get_owned_session(
    conn,
    academic_session_id,
    teacher_id
):

    row = conn.execute(
        """
        SELECT
            a.*,
            c.classroom_name,
            s.subject_name,
            s.subject_code

        FROM academic_sessions a

        JOIN classrooms c
            ON c.classroom_id = a.classroom_id

        JOIN subjects s
            ON s.subject_id = a.subject_id

        WHERE a.academic_session_id = ?
          AND a.teacher_id = ?
        """,
        (
            academic_session_id,
            teacher_id
        )
    ).fetchone()

    if row is None:

        raise LookupError(
            "Session not found"
        )

    return dict(row)


# ==========================================
# SUBJECT-WISE ATTENDANCE PERCENTAGE
# ==========================================

def calculate_subject_percentage(
    conn,
    student_id,
    classroom_id,
    subject_id,
    teacher_id
):

    row = conn.execute(
        """
        SELECT

            COUNT(*) AS total_classes,

            COALESCE(
                SUM(
                    CASE
                        WHEN ast.attendance_status =
                             'Present'
                        THEN 1
                        ELSE 0
                    END
                ),
                0
            ) AS present_classes

        FROM academic_session_students ast

        JOIN academic_sessions a

            ON a.academic_session_id =
               ast.academic_session_id

        WHERE ast.student_id = ?

          AND a.classroom_id = ?

          AND a.subject_id = ?

          AND a.teacher_id = ?

          AND a.status = 'completed'

          AND ast.attendance_status IN (
              'Present',
              'Absent'
          )
        """,
        (
            student_id,
            classroom_id,
            subject_id,
            teacher_id
        )
    ).fetchone()

    total = row["total_classes"]

    present = row["present_classes"]

    percentage = (

        round((present / total) * 100, 2)

        if total > 0

        else None
    )

    return {

        "total_classes": total,

        "present_classes": present,

        "absent_classes": total - present,

        "percentage": percentage
    }


# ==========================================
# GET SESSION ATTENDANCE DETAILS
# ==========================================

def get_review_details(
    academic_session_id,
    teacher_id
):

    with review_connection() as conn:

        session = get_owned_session(

            conn,

            academic_session_id,

            teacher_id
        )

        if session["status"] not in (
            "pending_review",
            "completed"
        ):

            raise ValueError(
                "Session is not ready for review"
            )


        rows = conn.execute(
            """
            SELECT

                s.student_id,

                s.name,

                s.roll_no,

                s.department,

                ast.attendance_status,

                a.status AS ai_status,

                a.duration,

                a.entry_time,

                a.exit_time

            FROM academic_session_students ast

            JOIN students s

                ON s.student_id = ast.student_id

            LEFT JOIN attendance a

                ON a.student_id = ast.student_id

                AND a.session_id = ?

            WHERE ast.academic_session_id = ?

            ORDER BY s.roll_no
            """,
            (
                session["engine_session_id"],
                academic_session_id
            )
        ).fetchall()

        students = []

        for row in rows:

            student = dict(row)

            student["ai_detected"] = (

                str(
                    student.get("ai_status") or ""
                ).strip().lower() == "present"
            )

            student["subject_attendance"] = (
                calculate_subject_percentage(

                    conn,

                    student["student_id"],

                    session["classroom_id"],

                    session["subject_id"],

                    teacher_id
                )
            )

            students.append(student)


        return {

            "session": session,

            "students": students
        }


# ==========================================
# FINALIZE ATTENDANCE
# ==========================================

def finalize_attendance(
    academic_session_id,
    teacher_id,
    records
):

    with review_connection() as conn:

        conn.execute("BEGIN IMMEDIATE")

        session = get_owned_session(

            conn,

            academic_session_id,

            teacher_id
        )

        if session["status"] == "completed":

            raise ValueError(
                "Attendance is already finalized"
            )

        if session["status"] != "pending_review":

            raise ValueError(
                "Session is not ready for finalization"
            )


        rows = conn.execute(
            """
            SELECT student_id

            FROM academic_session_students

            WHERE academic_session_id = ?
            """,
            (academic_session_id,)
        ).fetchall()


        expected_ids = {
            row["student_id"]
            for row in rows
        }

        submitted_ids = {
            record["student_id"]
            for record in records
        }


        if (

            not expected_ids

            or submitted_ids != expected_ids

            or len(records) != len(expected_ids)

        ):

            raise ValueError(
                "Submit exactly one attendance "
                "record for every assigned student"
            )


        # Validate attendance status

        for record in records:

            if record["status"] not in (
                "Present",
                "Absent"
            ):

                raise ValueError(
                    "Every student must be reviewed"
                )


        # Save verified attendance

        conn.executemany(
            """
            UPDATE academic_session_students

            SET attendance_status = ?

            WHERE academic_session_id = ?

              AND student_id = ?
            """,
            [
                (
                    record["status"],
                    academic_session_id,
                    record["student_id"]
                )
                for record in records
            ]
        )


        # Mark session completed

        conn.execute(
            """
            UPDATE academic_sessions

            SET status = 'completed'

            WHERE academic_session_id = ?

              AND teacher_id = ?
            """,
            (
                academic_session_id,
                teacher_id
            )
        )


        present = sum(

            record["status"] == "Present"

            for record in records
        )


        return {

            "message":
                "Attendance finalized successfully",

            "academic_session_id":
                academic_session_id,

            "total_students":
                len(records),

            "present_students":
                present,

            "absent_students":
                len(records) - present,

            "status":
                "completed"
        }