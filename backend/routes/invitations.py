from fastapi import (
    APIRouter,
    Depends,
    HTTPException
)

from database.db_manager import get_connection

from auth.invitation_manager import (
    create_invitation
)

from backend.routes.authentication import (
    require_teacher
)


router = APIRouter(
    prefix="/invitations",
    tags=["Student Invitations"]
)


@router.post("/student/{student_id}")
def generate_student_invitation(

    student_id: int,

    user: dict = Depends(require_teacher)

):

    conn = get_connection()

    try:

        student = conn.execute(
            """
            SELECT name, roll_no
            FROM students
            WHERE student_id = ?
            """,
            (student_id,)
        ).fetchone()

    finally:

        conn.close()

    if not student:

        raise HTTPException(
            status_code=404,
            detail="Student not found"
        )

    name, roll_no = student

    try:

        code = create_invitation(
            "student",
            roll_no
        )

    except ValueError as error:

        raise HTTPException(
            status_code=400,
            detail=str(error)
        )

    return {

        "status": "success",

        "message": "Invitation generated successfully",

        "student_id": student_id,

        "student_name": name,

        "roll_no": roll_no,

        "invitation_code": code,

        "validity_hours": 24
    }