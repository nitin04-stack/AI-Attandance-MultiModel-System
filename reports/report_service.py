import sqlite3

from datetime import date, datetime, timezone
from zoneinfo import ZoneInfo

from database.db_manager import get_connection


# India timezone for academic reports
REPORT_TIMEZONE = ZoneInfo("Asia/Kolkata")


def get_local_date(value):

    timestamp = datetime.fromisoformat(
        value.replace("Z", "+00:00")
    )

    if timestamp.tzinfo is None:

        timestamp = timestamp.replace(
            tzinfo=timezone.utc
        )

    return timestamp.astimezone(
        REPORT_TIMEZONE
    ).date()


def calculate_percentage(present, total):

    if total == 0:

        return None

    return round(
        present / total * 100,
        2
    )


# ==========================================
# GENERATE ATTENDANCE REPORT DATA
# ==========================================

def get_attendance_report(
    user,
    classroom_id=None,
    subject_id=None,
    student_id=None,
    start_date=None,
    end_date=None
):

    if (
        start_date
        and end_date
        and start_date > end_date
    ):

        raise ValueError(
            "Start date cannot be after end date"
        )

    conn = get_connection()

    conn.row_factory = sqlite3.Row

    try:

        conditions = [
            "a.status = 'completed'",
            """
            ast.attendance_status IN (
                'Present',
                'Absent'
            )
            """
        ]

        parameters = []


        # ==================================
        # ROLE-BASED ACCESS CONTROL
        # ==================================

        if user["role"] == "teacher":

            conditions.append(
                "a.teacher_id = ?"
            )

            parameters.append(
                user["user_id"]
            )

        elif user["role"] == "student":

            if not user.get("student_id"):

                raise PermissionError(
                    "Student profile not linked"
                )

            if (
                student_id is not None
                and student_id != user["student_id"]
            ):

                raise PermissionError(
                    "Cannot access another student's report"
                )

            student_id = user["student_id"]

        else:

            raise PermissionError(
                "Report access denied"
            )


        # ==================================
        # APPLY FILTERS
        # ==================================

        if classroom_id is not None:

            conditions.append(
                "a.classroom_id = ?"
            )

            parameters.append(classroom_id)


        if subject_id is not None:

            conditions.append(
                "a.subject_id = ?"
            )

            parameters.append(subject_id)


        if student_id is not None:

            conditions.append(
                "ast.student_id = ?"
            )

            parameters.append(student_id)


        where_clause = " AND ".join(
            conditions
        )


        # ==================================
        # RETRIEVE FINALIZED RECORDS
        # ==================================

        rows = conn.execute(
            f"""
            SELECT

                a.academic_session_id,

                a.started_at,

                a.classroom_id,

                a.subject_id,

                st.student_id,

                st.name AS student_name,

                st.roll_no,

                st.department,

                c.classroom_name,

                c.semester,

                s.subject_name,

                s.subject_code,

                ast.attendance_status AS status

            FROM academic_session_students ast

            JOIN academic_sessions a

                ON a.academic_session_id =
                   ast.academic_session_id

            JOIN students st

                ON st.student_id =
                   ast.student_id

            JOIN classrooms c

                ON c.classroom_id =
                   a.classroom_id

            JOIN subjects s

                ON s.subject_id =
                   a.subject_id

            WHERE {where_clause}

            ORDER BY a.started_at DESC,
                     st.roll_no
            """,
            parameters
        ).fetchall()


        # ==================================
        # DATE FILTERING
        # ==================================

        history = []

        for row in rows:

            record = dict(row)

            local_date = get_local_date(
                record["started_at"]
            )

            if (
                start_date
                and local_date < start_date
            ):

                continue

            if (
                end_date
                and local_date > end_date
            ):

                continue

            record["date"] = (
                local_date.isoformat()
            )

            history.append(record)


        # ==================================
        # CREATE STUDENT-WISE SUMMARY
        # ==================================

        grouped = {}

        for record in history:

            key = (

                record["student_id"],

                record["classroom_id"],

                record["subject_id"]
            )

            if key not in grouped:

                grouped[key] = {

                    "student_id":
                        record["student_id"],

                    "student_name":
                        record["student_name"],

                    "roll_no":
                        record["roll_no"],

                    "classroom":
                        record["classroom_name"],

                    "subject":
                        record["subject_name"],

                    "subject_code":
                        record["subject_code"],

                    "total_classes": 0,

                    "present_classes": 0,

                    "absent_classes": 0
                }

            item = grouped[key]

            item["total_classes"] += 1

            if record["status"] == "Present":

                item["present_classes"] += 1

            else:

                item["absent_classes"] += 1


        summary_rows = list(
            grouped.values()
        )

        for item in summary_rows:

            item["percentage"] = (
                calculate_percentage(

                    item["present_classes"],

                    item["total_classes"]
                )
            )


        summary_rows.sort(
            key=lambda item: (
                item["classroom"],
                item["subject"],
                item["roll_no"]
            )
        )


        # ==================================
        # OVERALL STATISTICS
        # ==================================

        total_records = len(history)

        present_records = sum(

            record["status"] == "Present"

            for record in history
        )

        unique_students = {

            record["student_id"]

            for record in history
        }

        unique_sessions = {

            record["academic_session_id"]

            for record in history
        }


        return {

            "generated_at": datetime.now(
                REPORT_TIMEZONE
            ).isoformat(timespec="seconds"),

            "generated_by":
                user.get("full_name", "User"),

            "role":
                user["role"],

            "filters": {

                "classroom_id":
                    classroom_id,

                "subject_id":
                    subject_id,

                "student_id":
                    student_id,

                "start_date":

                    start_date.isoformat()

                    if start_date

                    else None,

                "end_date":

                    end_date.isoformat()

                    if end_date

                    else None
            },

            "summary": {

                "total_students":
                    len(unique_students),

                "total_sessions":
                    len(unique_sessions),

                "total_records":
                    total_records,

                "present_records":
                    present_records,

                "absent_records":
                    total_records - present_records,

                "percentage":

                    calculate_percentage(

                        present_records,

                        total_records
                    )
            },

            "summary_rows":
                summary_rows,

            "history":
                history
        }

    finally:

        conn.close()