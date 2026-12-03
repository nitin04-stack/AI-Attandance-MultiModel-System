from fastapi import (
    APIRouter,
    Depends,
    HTTPException
)

from backend.routes.authentication import (
    require_student
)

from database.verified_attendance import (
    get_verified_attendance
)


router = APIRouter(

    prefix="/verified-attendance",

    tags=["Verified Student Attendance"]
)


# ==========================================
# GET PERSONAL VERIFIED ATTENDANCE
# ==========================================

@router.get("/me")
def my_verified_attendance(

    user: dict = Depends(require_student)

):

    student_id = user.get("student_id")

    if student_id is None:

        raise HTTPException(

            status_code=403,

            detail="Student profile is not linked"
        )

    try:

        return get_verified_attendance(
            student_id
        )

    except LookupError as error:

        raise HTTPException(

            status_code=404,

            detail=str(error)
        )