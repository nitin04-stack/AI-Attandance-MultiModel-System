from datetime import date, timedelta

import sqlite3

from database.db_manager import get_connection


def get_student_analytics(student_id, days=30):

    today = date.today()

    start_date = today - timedelta(
        days=days - 1
    )

    conn = get_connection()

    conn.row_factory = sqlite3.Row

    try:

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

        if not student:

            raise ValueError("Student not found")


        records = conn.execute(
            """
            SELECT
                session_id,
                date,
                duration,
                status
            FROM attendance
            WHERE student_id = ?
              AND date >= ?
              AND date <= ?
            ORDER BY date ASC
            """,
            (
                student_id,
                start_date.isoformat(),
                today.isoformat()
            )
        ).fetchall()

    finally:

        conn.close()


    # ==========================================
    # INITIALIZE DAILY RECORDS
    # ==========================================

    daily_data = {}

    for index in range(days):

        current_date = (
            start_date + timedelta(days=index)
        ).isoformat()

        daily_data[current_date] = {

            "date": current_date,

            "recorded_sessions": 0,

            "present_sessions": 0,

            "duration_seconds": 0
        }


    # ==========================================
    # PROCESS ATTENDANCE
    # ==========================================

    total_duration = 0

    present_sessions = set()

    recorded_sessions = set()


    for record in records:

        record_date = record["date"]

        session_id = record["session_id"]

        if record_date not in daily_data:

            continue

        recorded_sessions.add(session_id)

        daily_data[record_date][
            "recorded_sessions"
        ] += 1

        status = str(
            record["status"]
        ).strip().lower()


        if status == "present":

            duration = max(
                0,
                float(record["duration"] or 0)
            )

            present_sessions.add(session_id)

            total_duration += duration

            daily_data[record_date][
                "present_sessions"
            ] += 1

            daily_data[record_date][
                "duration_seconds"
            ] += duration


    # ==========================================
    # DAILY, WEEKLY AND MONTHLY ANALYTICS
    # ==========================================

    daily = []

    weekly_data = {}

    monthly_data = {}


    for current_date, item in daily_data.items():

        parsed_date = date.fromisoformat(
            current_date
        )

        week_start = (
            parsed_date - timedelta(
                days=parsed_date.weekday()
            )
        ).isoformat()

        month_key = parsed_date.strftime(
            "%Y-%m"
        )


        daily.append({

            **item,

            "duration_minutes": round(
                item["duration_seconds"] / 60,
                2
            )
        })


        for group, key in [

            (weekly_data, week_start),

            (monthly_data, month_key)
        ]:

            if key not in group:

                group[key] = {

                    "period": key,

                    "recorded_sessions": 0,

                    "present_sessions": 0,

                    "duration_seconds": 0
                }

            group[key]["recorded_sessions"] += (
                item["recorded_sessions"]
            )

            group[key]["present_sessions"] += (
                item["present_sessions"]
            )

            group[key]["duration_seconds"] += (
                item["duration_seconds"]
            )


    def format_group(group):

        return [

            {

                **item,

                "duration_minutes": round(
                    item["duration_seconds"] / 60,
                    2
                )
            }

            for item in group.values()
        ]


    average_duration = (

        total_duration / len(present_sessions)

        if present_sessions

        else 0
    )


    return {

        "student": dict(student),

        "period": {

            "days": days,

            "start_date": start_date.isoformat(),

            "end_date": today.isoformat()
        },

        "summary": {

            "recorded_sessions":
                len(recorded_sessions),

            "present_sessions":
                len(present_sessions),

            "total_duration_seconds":
                round(total_duration, 2),

            "average_duration_seconds":
                round(average_duration, 2)
        },

        "daily": daily,

        "weekly": format_group(weekly_data),

        "monthly": format_group(monthly_data)
    }