import sqlite3

from datetime import datetime
from pathlib import Path

from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel, Field

from database.db_manager import get_connection
from backend.routes.session import check_control_request


router = APIRouter(
    prefix="/students",
    tags=["Student Management"]
)

STUDENT_DB = (
    Path(__file__).resolve().parents[2]
    / "student_db"
)


class StudentCreate(BaseModel):

    name: str = Field(min_length=2, max_length=100)

    roll_no: str = Field(min_length=1, max_length=50)

    department: str = Field(min_length=1, max_length=100)


# ==========================================
# Register Student
# ==========================================

@router.post("/register", status_code=201)
def register_student(
    student: StudentCreate,
    request: Request
):

    check_control_request(request)

    name = student.name.strip()

    roll_no = student.roll_no.strip().upper()

    department = student.department.strip()

    if not name or not roll_no or not department:

        raise HTTPException(
            status_code=400,
            detail="All fields are required"
        )

    conn = get_connection()

    try:

        conn.execute("BEGIN IMMEDIATE")

        existing = conn.execute(
            """
            SELECT student_id
            FROM students
            WHERE UPPER(roll_no) = ?
            """,
            (roll_no,)
        ).fetchone()

        if existing:

            raise HTTPException(
                status_code=409,
                detail="Roll number already registered"
            )

        cursor = conn.execute(
            """
            INSERT INTO students
            (name, roll_no, department, created_at)
            VALUES (?, ?, ?, ?)
            """,
            (
                name,
                roll_no,
                department,
                datetime.now().isoformat()
            )
        )

        student_id = cursor.lastrowid

        conn.commit()

        return {
            "status": "success",
            "message": "Student registered successfully",
            "student_id": student_id,
            "name": name,
            "roll_no": roll_no,
            "department": department
        }

    except sqlite3.IntegrityError:

        conn.rollback()

        raise HTTPException(
            status_code=409,
            detail="Student registration conflict"
        )

    finally:

        conn.close()


# ==========================================
# Get Registered Students
# ==========================================

@router.get("/")
def get_students():

    conn = get_connection()

    conn.row_factory = sqlite3.Row

    try:

        records = conn.execute(
            """
            SELECT student_id, name,
                   roll_no, department, created_at
            FROM students
            ORDER BY student_id DESC
            """
        ).fetchall()

    finally:

        conn.close()

    students = []

    for record in records:

        student = dict(record)

        folder = STUDENT_DB / str(
            student["student_id"]
        )

        face_count = sum(
            1 for file in folder.glob("*.jpg")
            if file.is_file()
        )

        student["face_samples"] = face_count

        student["enrollment_status"] = (
            "Samples collected"
            if face_count >= 5
            else "Pending"
        )

        students.append(student)

    return {
        "total_students": len(students),

        "enrolled_students": sum(
            1 for student in students
            if student["face_samples"] >= 5
        ),

        "students": students
    }