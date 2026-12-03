from typing import Literal

from fastapi import (
    APIRouter,
    Depends,
    HTTPException
)

from pydantic import BaseModel, Field

from backend.routes.authentication import (
    require_teacher
)

from database.attendance_review import (
    get_review_sessions,
    get_review_details,
    finalize_attendance
)


router = APIRouter(

    prefix="/attendance-review",

    tags=["Attendance Review"]
)


# ==========================================
# REQUEST MODELS
# ==========================================

class AttendanceRecord(BaseModel):

    student_id: int = Field(gt=0)

    status: Literal[
        "Present",
        "Absent"
    ]


class FinalizeRequest(BaseModel):

    records: list[AttendanceRecord] = Field(
        min_length=1
    )


# ==========================================
# GET ALL REVIEWABLE SESSIONS
# ==========================================

@router.get("/sessions")
def review_sessions(

    user: dict = Depends(require_teacher)

):

    return {

        "sessions": get_review_sessions(
            user["user_id"]
        )
    }


# ==========================================
# GET SESSION DETAILS
# ==========================================

@router.get("/sessions/{academic_session_id}")
def review_details(

    academic_session_id: str,

    user: dict = Depends(require_teacher)

):

    try:

        return get_review_details(

            academic_session_id,

            user["user_id"]
        )

    except LookupError as error:

        raise HTTPException(

            status_code=404,

            detail=str(error)
        )

    except ValueError as error:

        raise HTTPException(

            status_code=400,

            detail=str(error)
        )


# ==========================================
# FINALIZE SESSION ATTENDANCE
# ==========================================

@router.post(
    "/sessions/{academic_session_id}/finalize"
)
def finalize_session(

    academic_session_id: str,

    data: FinalizeRequest,

    user: dict = Depends(require_teacher)

):

    try:

        return finalize_attendance(

            academic_session_id,

            user["user_id"],

            [
                record.model_dump()

                for record in data.records
            ]
        )

    except LookupError as error:

        raise HTTPException(

            status_code=404,

            detail=str(error)
        )

    except ValueError as error:

        raise HTTPException(

            status_code=400,

            detail=str(error)
        )