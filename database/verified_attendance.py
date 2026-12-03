import sqlite3

from database.db_manager import get_connection


# ==========================================
# CALCULATE ATTENDANCE PERCENTAGE
# ==========================================

def calculate_percentage(present, total):

    if total <= 0:
        return None

    return round(
        (present / total) * 100,
        2
    )


# ==========================================
# GET VERIFIED STUDENT ATTENDANCE
# ==========================================

def get_verified_attendance(student_id):

    conn = get_connection()

    conn.row_factory = sqlite3.Row

    try:

        # Verify student exists

        student = conn.execute(
            """
            SELECT
                student_id,
                name,
                roll_no,
                department
            FROM students
            WHERE student_id = ?
            """,
            (student_id,)
        ).fetchone()


        if student is None:

            raise LookupError(
                "Student not found"
            )


        # ==================================
        # SUBJECT-WISE ATTENDANCE
        # ==================================

        subject_rows = conn.execute(
            """
            SELECT

                s.subject_id,

                s.subject_name,

                s.subject_code,

                c.classroom_id,

                c.classroom_name,

                c.semester,

                c.section,

                COUNT(*) AS total_classes,

                SUM(
                    CASE
                        WHEN ast.attendance_status =
                             'Present'
                        THEN 1
                        ELSE 0
                    END
                ) AS present_classes,

                SUM(
                    CASE
                        WHEN ast.attendance_status =
                             'Absent'
                        THEN 1
                        ELSE 0
                    END
                ) AS absent_classes

            FROM academic_session_students ast

            JOIN academic_sessions a

                ON a.academic_session_id =
                   ast.academic_session_id

            JOIN subjects s

                ON s.subject_id = a.subject_id

            JOIN classrooms c

                ON c.classroom_id = a.classroom_id

            WHERE ast.student_id = ?

              AND a.status = 'completed'

              AND ast.attendance_status IN (
                  'Present',
                  'Absent'
              )

            GROUP BY

                s.subject_id,

                c.classroom_id

            ORDER BY

                c.semester DESC,

                s.subject_name
            """,
            (student_id,)
        ).fetchall()


        # ==================================
        # VERIFIED ATTENDANCE HISTORY
        # ==================================

        history_rows = conn.execute(
            """
            SELECT

                a.academic_session_id,

                a.started_at,

                a.ended_at,

                s.subject_id,

                s.subject_name,

                s.subject_code,

                c.classroom_id,

                c.classroom_name,

                c.semester,

                ast.attendance_status AS status

            FROM academic_session_students ast

            JOIN academic_sessions a

                ON a.academic_session_id =
                   ast.academic_session_id

            JOIN subjects s

                ON s.subject_id = a.subject_id

            JOIN classrooms c

                ON c.classroom_id = a.classroom_id

            WHERE ast.student_id = ?

              AND a.status = 'completed'

              AND ast.attendance_status IN (
                  'Present',
                  'Absent'
              )

            ORDER BY a.started_at DESC
            """,
            (student_id,)
        ).fetchall()


        # ==================================
        # PENDING REVIEW COUNT
        # ==================================

        pending_row = conn.execute(
            """
            SELECT COUNT(*) AS pending_sessions

            FROM academic_session_students ast

            JOIN academic_sessions a

                ON a.academic_session_id =
                   ast.academic_session_id

            WHERE ast.student_id = ?

              AND a.status = 'pending_review'
            """,
            (student_id,)
        ).fetchone()


        # ==================================
        # PREPARE SUBJECT SUMMARY
        # ==================================

        subjects = []

        total_classes = 0

        total_present = 0

        total_absent = 0


        for row in subject_rows:

            subject = dict(row)

            subject["percentage"] = (
                calculate_percentage(

                    subject["present_classes"],

                    subject["total_classes"]
                )
            )

            subjects.append(subject)


            total_classes += subject[
                "total_classes"
            ]

            total_present += subject[
                "present_classes"
            ]

            total_absent += subject[
                "absent_classes"
            ]


        # ==================================
        # FINAL RESPONSE
        # ==================================

        return {

            "student": dict(student),

            "summary": {

                "total_classes":
                    total_classes,

                "present_classes":
                    total_present,

                "absent_classes":
                    total_absent,

                "overall_percentage":

                    calculate_percentage(

                        total_present,

                        total_classes
                    ),

                "total_subjects":

                    len({
                        item["subject_id"]

                        for item in subjects
                    }),

                "pending_sessions":

                    pending_row["pending_sessions"]
            },

            "subjects": subjects,

            "history": [

                dict(row)

                for row in history_rows
            ]
        }

    finally:

        conn.close()