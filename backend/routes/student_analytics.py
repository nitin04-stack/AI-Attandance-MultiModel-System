from fastapi import (
    APIRouter,
    Depends,
    HTTPException,
    Query
)

from backend.student_analytics_service import (
    get_student_analytics
)

from backend.routes.authentication import (
    require_student,
    require_teacher
)


router = APIRouter(

    prefix="/student-analytics",

    tags=["Student Analytics"]
)


# ==========================================
# STUDENT PERSONAL ANALYTICS
# ==========================================

@router.get("/me")
def personal_analytics(

    days: int = Query(
        default=30,
        ge=1,
        le=365
    ),

    user: dict = Depends(require_student)

):

    try:

        return get_student_analytics(

            student_id=user["student_id"],

            days=days
        )

    except ValueError as error:

        raise HTTPException(

            status_code=404,

            detail=str(error)
        )


# ==========================================
# TEACHER STUDENT ANALYTICS
# ==========================================

@router.get("/student/{student_id}")
def teacher_student_analytics(

    student_id: int,

    days: int = Query(
        default=30,
        ge=1,
        le=365
    ),

    user: dict = Depends(require_teacher)

):

    try:

        return get_student_analytics(

            student_id=student_id,

            days=days
        )

    except ValueError as error:

        raise HTTPException(

            status_code=404,

            detail=str(error)
        )