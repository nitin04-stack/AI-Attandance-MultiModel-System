import sqlite3

from fastapi import (
    APIRouter,
    Depends,
    HTTPException
)

from pydantic import BaseModel, Field

from backend.routes.authentication import require_teacher

from backend.routes.academic import (
    academic_connection,
    get_owned_classroom,
    clean
)


router = APIRouter(
    prefix="/academic-edit",
    tags=["Academic Editing"]
)


class SubjectUpdate(BaseModel):

    subject_name: str = Field(
        min_length=2,
        max_length=150
    )

    subject_code: str = Field(
        min_length=1,
        max_length=30
    )

    department: str = Field(
        min_length=1,
        max_length=100
    )

    semester: int = Field(ge=1, le=8)


class ClassroomUpdate(BaseModel):

    classroom_name: str = Field(
        min_length=2,
        max_length=150
    )

    department: str = Field(
        min_length=1,
        max_length=100
    )

    semester: int = Field(ge=1, le=8)

    section: str = Field(
        min_length=1,
        max_length=20
    )


class StudentTransfer(BaseModel):

    student_id: int = Field(gt=0)

    source_classroom_id: int = Field(gt=0)

    target_classroom_id: int = Field(gt=0)


def get_owned_subject(conn, subject_id, teacher_id):

    row = conn.execute(
        """
        SELECT *
        FROM subjects
        WHERE subject_id = ?
          AND teacher_id = ?
        """,
        (subject_id, teacher_id)
    ).fetchone()

    if row is None:

        raise HTTPException(
            status_code=404,
            detail="Subject not found"
        )

    return row


def ensure_classroom_idle(conn, classroom_id):

    row = conn.execute(
        """
        SELECT 1
        FROM academic_sessions
        WHERE classroom_id = ?
          AND status IN ('starting', 'running')
        LIMIT 1
        """,
        (classroom_id,)
    ).fetchone()

    if row:

        raise HTTPException(
            status_code=409,
            detail="Stop the active classroom session first"
        )


# ==========================================
# EDIT SUBJECT
# ==========================================

@router.post("/subjects/{subject_id}/update")
def update_subject(
    subject_id: int,
    data: SubjectUpdate,
    user: dict = Depends(require_teacher)
):

    try:

        with academic_connection() as conn:

            conn.execute("BEGIN IMMEDIATE")

            subject = get_owned_subject(
                conn,
                subject_id,
                user["user_id"]
            )

            history = conn.execute(
                """
                SELECT 1
                FROM academic_sessions
                WHERE subject_id = ?
                LIMIT 1
                """,
                (subject_id,)
            ).fetchone()

            if history:

                raise HTTPException(
                    status_code=409,
                    detail=(
                        "Subject has historical sessions. "
                        "Create a new subject instead."
                    )
                )

            department = clean(data.department)

            conflict = conn.execute(
                """
                SELECT 1
                FROM classroom_subjects cs
                JOIN classrooms c
                  ON c.classroom_id = cs.classroom_id
                WHERE cs.subject_id = ?
                  AND (
                    LOWER(c.department) != LOWER(?)
                    OR c.semester != ?
                  )
                LIMIT 1
                """,
                (
                    subject_id,
                    department,
                    data.semester
                )
            ).fetchone()

            if conflict:

                raise HTTPException(
                    status_code=409,
                    detail="Remove incompatible classroom assignments first"
                )

            conn.execute(
                """
                UPDATE subjects
                SET subject_name = ?,
                    subject_code = ?,
                    department = ?,
                    semester = ?
                WHERE subject_id = ?
                  AND teacher_id = ?
                """,
                (
                    clean(data.subject_name),
                    clean(data.subject_code).upper(),
                    department,
                    data.semester,
                    subject_id,
                    user["user_id"]
                )
            )

    except sqlite3.IntegrityError:

        raise HTTPException(
            status_code=409,
            detail="Subject code already exists"
        )

    return {
        "message": "Subject updated successfully"
    }


# ==========================================
# EDIT CLASSROOM
# ==========================================

@router.post("/classrooms/{classroom_id}/update")
def update_classroom(
    classroom_id: int,
    data: ClassroomUpdate,
    user: dict = Depends(require_teacher)
):

    try:

        with academic_connection() as conn:

            conn.execute("BEGIN IMMEDIATE")

            get_owned_classroom(
                conn,
                classroom_id,
                user["user_id"]
            )

            ensure_classroom_idle(
                conn,
                classroom_id
            )

            history = conn.execute(
                """
                SELECT 1
                FROM academic_sessions
                WHERE classroom_id = ?
                LIMIT 1
                """,
                (classroom_id,)
            ).fetchone()

            if history:

                raise HTTPException(
                    status_code=409,
                    detail=(
                        "Classroom has historical attendance. "
                        "Create a new classroom for academic changes."
                    )
                )

            department = clean(data.department)

            student_conflict = conn.execute(
                """
                SELECT 1
                FROM classroom_students cs
                JOIN students s
                  ON s.student_id = cs.student_id
                WHERE cs.classroom_id = ?
                  AND LOWER(s.department) != LOWER(?)
                LIMIT 1
                """,
                (classroom_id, department)
            ).fetchone()

            subject_conflict = conn.execute(
                """
                SELECT 1
                FROM classroom_subjects cs
                JOIN subjects s
                  ON s.subject_id = cs.subject_id
                WHERE cs.classroom_id = ?
                  AND (
                    LOWER(s.department) != LOWER(?)
                    OR s.semester != ?
                  )
                LIMIT 1
                """,
                (
                    classroom_id,
                    department,
                    data.semester
                )
            ).fetchone()

            if student_conflict or subject_conflict:

                raise HTTPException(
                    status_code=409,
                    detail="Remove incompatible assignments first"
                )

            conn.execute(
                """
                UPDATE classrooms
                SET classroom_name = ?,
                    department = ?,
                    semester = ?,
                    section = ?
                WHERE classroom_id = ?
                  AND teacher_id = ?
                """,
                (
                    clean(data.classroom_name),
                    department,
                    data.semester,
                    clean(data.section).upper(),
                    classroom_id,
                    user["user_id"]
                )
            )

    except sqlite3.IntegrityError:

        raise HTTPException(
            status_code=409,
            detail="Classroom name already exists"
        )

    return {
        "message": "Classroom updated successfully"
    }


# ==========================================
# DELETE SUBJECT
# ==========================================

@router.post("/subjects/{subject_id}/delete")
def delete_subject(
    subject_id: int,
    user: dict = Depends(require_teacher)
):

    with academic_connection() as conn:

        conn.execute("BEGIN IMMEDIATE")

        get_owned_subject(
            conn,
            subject_id,
            user["user_id"]
        )

        history = conn.execute(
            """
            SELECT 1
            FROM academic_sessions
            WHERE subject_id = ?
            LIMIT 1
            """,
            (subject_id,)
        ).fetchone()

        if history:

            raise HTTPException(
                status_code=409,
                detail="Cannot delete subject with attendance history"
            )

        conn.execute(
            """
            DELETE FROM classroom_subjects
            WHERE subject_id = ?
            """,
            (subject_id,)
        )

        conn.execute(
            """
            DELETE FROM subjects
            WHERE subject_id = ?
              AND teacher_id = ?
            """,
            (subject_id, user["user_id"])
        )

    return {
        "message": "Subject deleted successfully"
    }


# ==========================================
# DELETE CLASSROOM
# ==========================================

@router.post("/classrooms/{classroom_id}/delete")
def delete_classroom(
    classroom_id: int,
    user: dict = Depends(require_teacher)
):

    with academic_connection() as conn:

        conn.execute("BEGIN IMMEDIATE")

        get_owned_classroom(
            conn,
            classroom_id,
            user["user_id"]
        )

        history = conn.execute(
            """
            SELECT 1
            FROM academic_sessions
            WHERE classroom_id = ?
            LIMIT 1
            """,
            (classroom_id,)
        ).fetchone()

        if history:

            raise HTTPException(
                status_code=409,
                detail="Cannot delete classroom with attendance history"
            )

        conn.execute(
            """
            DELETE FROM classroom_students
            WHERE classroom_id = ?
            """,
            (classroom_id,)
        )

        conn.execute(
            """
            DELETE FROM classroom_subjects
            WHERE classroom_id = ?
            """,
            (classroom_id,)
        )

        conn.execute(
            """
            DELETE FROM classrooms
            WHERE classroom_id = ?
              AND teacher_id = ?
            """,
            (classroom_id, user["user_id"])
        )

    return {
        "message": "Classroom deleted successfully"
    }


# ==========================================
# REMOVE STUDENT
# ==========================================

@router.post(
    "/classrooms/{classroom_id}/students/{student_id}/remove"
)
def remove_student(
    classroom_id: int,
    student_id: int,
    user: dict = Depends(require_teacher)
):

    with academic_connection() as conn:

        conn.execute("BEGIN IMMEDIATE")

        get_owned_classroom(
            conn,
            classroom_id,
            user["user_id"]
        )

        ensure_classroom_idle(
            conn,
            classroom_id
        )

        cursor = conn.execute(
            """
            DELETE FROM classroom_students
            WHERE classroom_id = ?
              AND student_id = ?
            """,
            (classroom_id, student_id)
        )

        if cursor.rowcount != 1:

            raise HTTPException(
                status_code=404,
                detail="Student assignment not found"
            )

    return {
        "message": "Student removed from classroom"
    }


# ==========================================
# REMOVE SUBJECT ASSIGNMENT
# ==========================================

@router.post(
    "/classrooms/{classroom_id}/subjects/{subject_id}/remove"
)
def remove_subject(
    classroom_id: int,
    subject_id: int,
    user: dict = Depends(require_teacher)
):

    with academic_connection() as conn:

        conn.execute("BEGIN IMMEDIATE")

        get_owned_classroom(
            conn,
            classroom_id,
            user["user_id"]
        )

        get_owned_subject(
            conn,
            subject_id,
            user["user_id"]
        )

        ensure_classroom_idle(
            conn,
            classroom_id
        )

        cursor = conn.execute(
            """
            DELETE FROM classroom_subjects
            WHERE classroom_id = ?
              AND subject_id = ?
            """,
            (classroom_id, subject_id)
        )

        if cursor.rowcount != 1:

            raise HTTPException(
                status_code=404,
                detail="Subject assignment not found"
            )

    return {
        "message": "Subject removed from classroom"
    }


# ==========================================
# TRANSFER STUDENT
# ==========================================

@router.post("/students/transfer")
def transfer_student(
    data: StudentTransfer,
    user: dict = Depends(require_teacher)
):

    if (
        data.source_classroom_id
        == data.target_classroom_id
    ):

        raise HTTPException(
            status_code=400,
            detail="Select a different classroom"
        )

    with academic_connection() as conn:

        conn.execute("BEGIN IMMEDIATE")

        source = get_owned_classroom(
            conn,
            data.source_classroom_id,
            user["user_id"]
        )

        target = get_owned_classroom(
            conn,
            data.target_classroom_id,
            user["user_id"]
        )

        ensure_classroom_idle(
            conn,
            data.source_classroom_id
        )

        ensure_classroom_idle(
            conn,
            data.target_classroom_id
        )

        student = conn.execute(
            """
            SELECT *
            FROM students
            WHERE student_id = ?
            """,
            (data.student_id,)
        ).fetchone()

        if not student:

            raise HTTPException(
                status_code=404,
                detail="Student not found"
            )

        if (
            student["department"].casefold()
            != target["department"].casefold()
        ):

            raise HTTPException(
                status_code=400,
                detail="Student department does not match"
            )

        cursor = conn.execute(
            """
            DELETE FROM classroom_students
            WHERE classroom_id = ?
              AND student_id = ?
            """,
            (
                data.source_classroom_id,
                data.student_id
            )
        )

        if cursor.rowcount != 1:

            raise HTTPException(
                status_code=404,
                detail="Source assignment not found"
            )

        conn.execute(
            """
            INSERT INTO classroom_students (
                classroom_id,
                student_id
            )
            VALUES (?, ?)
            ON CONFLICT(
                classroom_id,
                student_id
            )
            DO NOTHING
            """,
            (
                data.target_classroom_id,
                data.student_id
            )
        )

    return {
        "message": "Student transferred successfully"
    }