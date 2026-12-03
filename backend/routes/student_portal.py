from fastapi import (
    APIRouter,
    Depends,
    HTTPException
)

import sqlite3

from database.db_manager import get_connection

from backend.routes.authentication import (
    require_student
)


router = APIRouter(
    prefix="/student-portal",
    tags=["Student Portal"]
)


# ==========================================
# STUDENT PROFILE
# ==========================================

@router.get("/profile")
def get_student_profile(
    user: dict = Depends(require_student)
):

    student_id = user["student_id"]

    conn = get_connection()

    conn.row_factory = sqlite3.Row

    try:

        student = conn.execute(
            """
            SELECT
                student_id,
                name,
                roll_no,
                department,
                created_at
            FROM students
            WHERE student_id = ?
            """,
            (student_id,)
        ).fetchone()

    finally:

        conn.close()

    if student is None:

        raise HTTPException(
            status_code=404,
            detail="Student profile not found"
        )

    profile = dict(student)

    profile["username"] = user["username"]

    profile["role"] = user["role"]

    return profile


# ==========================================
# PERSONAL ATTENDANCE
# ==========================================

@router.get("/attendance")
def get_personal_attendance(
    user: dict = Depends(require_student)
):

    student_id = user["student_id"]

    conn = get_connection()

    conn.row_factory = sqlite3.Row

    try:

        records = conn.execute(
            """
            SELECT
                attendance_id,
                session_id,
                date,
                entry_time,
                exit_time,
                duration,
                status
            FROM attendance
            WHERE student_id = ?
            ORDER BY date DESC,
                     attendance_id DESC
            """,
            (student_id,)
        ).fetchall()

    finally:

        conn.close()

    attendance = [
        dict(record)
        for record in records
    ]

    present_records = [

        record
        for record in attendance

        if str(
            record["status"]
        ).strip().lower() == "present"
    ]

    recorded_sessions = len({

        record["session_id"]

        for record in attendance
    })

    present_sessions = len({

        record["session_id"]

        for record in present_records
    })

    total_duration = sum(

        max(0, float(record["duration"] or 0))

        for record in present_records
    )

    last_attendance = (
        present_records[0]["date"]
        if present_records
        else None
    )

    return {

        "student_id": student_id,

        "summary": {

            "recorded_sessions":
                recorded_sessions,

            "present_sessions":
                present_sessions,

            "total_duration_seconds":
                round(total_duration, 2),

            "last_attendance":
                last_attendance
        },

        "attendance": attendance
    }