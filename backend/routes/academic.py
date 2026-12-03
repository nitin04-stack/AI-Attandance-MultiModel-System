import sqlite3

from contextlib import contextmanager

from fastapi import (
    APIRouter,
    Depends,
    HTTPException
)

from pydantic import (
    BaseModel,
    Field
)

from database.db_manager import get_connection

from backend.routes.authentication import (
    require_teacher
)


router = APIRouter(

    prefix="/academic",

    tags=["Academic Management"]
)


# ==========================================
# DATABASE CONNECTION
# ==========================================

@contextmanager
def academic_connection():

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


def clean(value):

    result = value.strip()

    if not result:

        raise HTTPException(
            status_code=400,
            detail="Fields cannot be empty"
        )

    return result


# ==========================================
# REQUEST MODELS
# ==========================================

class SubjectCreate(BaseModel):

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

    semester: int = Field(
        ge=1,
        le=8
    )


class ClassroomCreate(BaseModel):

    classroom_name: str = Field(
        min_length=2,
        max_length=150
    )

    department: str = Field(
        min_length=1,
        max_length=100
    )

    semester: int = Field(
        ge=1,
        le=8
    )

    section: str = Field(
        min_length=1,
        max_length=20
    )


class StudentAssignment(BaseModel):

    student_ids: list[int] = Field(
        min_length=1,
        max_length=200
    )


class SubjectAssignment(BaseModel):

    subject_id: int = Field(gt=0)


# ==========================================
# VERIFY CLASSROOM OWNERSHIP
# ==========================================

def get_owned_classroom(
    conn,
    classroom_id,
    teacher_id
):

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

        raise HTTPException(
            status_code=404,
            detail="Classroom not found"
        )

    return classroom


# ==========================================
# CREATE SUBJECT
# ==========================================

@router.post("/subjects", status_code=201)
def create_subject(

    data: SubjectCreate,

    user: dict = Depends(require_teacher)

):

    try:

        with academic_connection() as conn:

            cursor = conn.execute(
                """
                INSERT INTO subjects (
                    subject_name,
                    subject_code,
                    department,
                    semester,
                    teacher_id
                )
                VALUES (?, ?, ?, ?, ?)
                """,
                (
                    clean(data.subject_name),

                    clean(data.subject_code).upper(),

                    clean(data.department),

                    data.semester,

                    user["user_id"]
                )
            )

            subject_id = cursor.lastrowid

    except sqlite3.IntegrityError:

        raise HTTPException(
            status_code=409,
            detail="Subject code already exists"
        )

    return {

        "message": "Subject created successfully",

        "subject_id": subject_id
    }


# ==========================================
# GET SUBJECTS
# ==========================================

@router.get("/subjects")
def get_subjects(
    user: dict = Depends(require_teacher)
):

    with academic_connection() as conn:

        rows = conn.execute(
            """
            SELECT *
            FROM subjects
            WHERE teacher_id = ?
            ORDER BY semester, subject_name
            """,
            (user["user_id"],)
        ).fetchall()

        return {

            "subjects": [
                dict(row)
                for row in rows
            ]
        }


# ==========================================
# CREATE CLASSROOM
# ==========================================

@router.post("/classrooms", status_code=201)
def create_classroom(

    data: ClassroomCreate,

    user: dict = Depends(require_teacher)

):

    try:

        with academic_connection() as conn:

            cursor = conn.execute(
                """
                INSERT INTO classrooms (
                    classroom_name,
                    department,
                    semester,
                    section,
                    teacher_id
                )
                VALUES (?, ?, ?, ?, ?)
                """,
                (
                    clean(data.classroom_name),

                    clean(data.department),

                    data.semester,

                    clean(data.section).upper(),

                    user["user_id"]
                )
            )

            classroom_id = cursor.lastrowid

    except sqlite3.IntegrityError:

        raise HTTPException(
            status_code=409,
            detail="Classroom already exists"
        )

    return {

        "message": "Classroom created successfully",

        "classroom_id": classroom_id
    }


# ==========================================
# GET CLASSROOMS
# ==========================================

@router.get("/classrooms")
def get_classrooms(
    user: dict = Depends(require_teacher)
):

    with academic_connection() as conn:

        rows = conn.execute(
            """
            SELECT
                c.*,

                (
                    SELECT COUNT(*)
                    FROM classroom_students cs
                    WHERE cs.classroom_id =
                          c.classroom_id
                ) AS student_count,

                (
                    SELECT COUNT(*)
                    FROM classroom_subjects cs
                    WHERE cs.classroom_id =
                          c.classroom_id
                ) AS subject_count

            FROM classrooms c

            WHERE c.teacher_id = ?

            ORDER BY c.classroom_id DESC
            """,
            (user["user_id"],)
        ).fetchall()

        return {

            "classrooms": [
                dict(row)
                for row in rows
            ]
        }


# ==========================================
# ASSIGN STUDENTS
# ==========================================

@router.post("/classrooms/{classroom_id}/students")
def assign_students(

    classroom_id: int,

    data: StudentAssignment,

    user: dict = Depends(require_teacher)

):

    assigned = 0

    with academic_connection() as conn:

        conn.execute("BEGIN IMMEDIATE")

        classroom = get_owned_classroom(
            conn,
            classroom_id,
            user["user_id"]
        )

        student_ids = list(
            set(data.student_ids)
        )

        for student_id in student_ids:

            student = conn.execute(
                """
                SELECT student_id, department
                FROM students
                WHERE student_id = ?
                """,
                (student_id,)
            ).fetchone()

            if not student:

                raise HTTPException(
                    status_code=404,
                    detail="Student not found"
                )

            if (
                student["department"].casefold()
                != classroom["department"].casefold()
            ):

                raise HTTPException(
                    status_code=400,
                    detail="Student department does not match classroom"
                )

            cursor = conn.execute(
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
                    classroom_id,
                    student_id
                )
            )

            assigned += cursor.rowcount

    return {

        "message": "Student assignments saved",

        "assigned_count": assigned
    }


# ==========================================
# ASSIGN SUBJECT
# ==========================================

@router.post("/classrooms/{classroom_id}/subjects")
def assign_subject(

    classroom_id: int,

    data: SubjectAssignment,

    user: dict = Depends(require_teacher)

):

    with academic_connection() as conn:

        conn.execute("BEGIN IMMEDIATE")

        classroom = get_owned_classroom(
            conn,
            classroom_id,
            user["user_id"]
        )

        subject = conn.execute(
            """
            SELECT *
            FROM subjects
            WHERE subject_id = ?
              AND teacher_id = ?
            """,
            (
                data.subject_id,
                user["user_id"]
            )
        ).fetchone()

        if not subject:

            raise HTTPException(
                status_code=404,
                detail="Subject not found"
            )

        if (
            subject["department"].casefold()
            != classroom["department"].casefold()

            or subject["semester"]
            != classroom["semester"]
        ):

            raise HTTPException(
                status_code=400,
                detail="Subject department or semester does not match"
            )

        conn.execute(
            """
            INSERT INTO classroom_subjects (
                classroom_id,
                subject_id
            )
            VALUES (?, ?)

            ON CONFLICT(
                classroom_id,
                subject_id
            )
            DO NOTHING
            """,
            (
                classroom_id,
                data.subject_id
            )
        )

    return {

        "message": "Subject assigned successfully"
    }


# ==========================================
# GET CLASSROOM DETAILS
# ==========================================

@router.get("/classrooms/{classroom_id}")
def get_classroom_details(

    classroom_id: int,

    user: dict = Depends(require_teacher)

):

    with academic_connection() as conn:

        classroom = get_owned_classroom(
            conn,
            classroom_id,
            user["user_id"]
        )

        students = conn.execute(
            """
            SELECT
                s.student_id,
                s.name,
                s.roll_no,
                s.department

            FROM classroom_students cs

            JOIN students s
                ON s.student_id = cs.student_id

            WHERE cs.classroom_id = ?

            ORDER BY s.name
            """,
            (classroom_id,)
        ).fetchall()

        subjects = conn.execute(
            """
            SELECT
                s.subject_id,
                s.subject_name,
                s.subject_code,
                s.semester

            FROM classroom_subjects cs

            JOIN subjects s
                ON s.subject_id = cs.subject_id

            WHERE cs.classroom_id = ?
              AND s.teacher_id = ?

            ORDER BY s.subject_name
            """,
            (
                classroom_id,
                user["user_id"]
            )
        ).fetchall()

        return {

            "classroom": dict(classroom),

            "students": [
                dict(row)
                for row in students
            ],

            "subjects": [
                dict(row)
                for row in subjects
            ]
        }