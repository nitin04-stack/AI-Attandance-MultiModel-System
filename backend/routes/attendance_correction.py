from typing import Literal

from fastapi import (
    APIRouter,
    Depends,
    HTTPException
)

from pydantic import BaseModel, Field

from backend.routes.authentication import require_teacher

from database.attendance_correction import (
    correct_attendance,
    get_audit_history
)


router = APIRouter(
    prefix="/attendance-correction",
    tags=["Attendance Correction"]
)


class CorrectionRequest(BaseModel):

    student_id: int = Field(gt=0)

    new_status: Literal[
        "Present",
        "Absent"
    ]

    reason: str = Field(
        min_length=5,
        max_length=500
    )


@router.post("/{session_id}")
def update_attendance(
    session_id: str,
    data: CorrectionRequest,
    user: dict = Depends(require_teacher)
):

    try:

        return correct_attendance(
            session_id=session_id,
            student_id=data.student_id,
            teacher_id=user["user_id"],
            new_status=data.new_status,
            reason=data.reason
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


@router.get("/{session_id}/history")
def attendance_history(
    session_id: str,
    user: dict = Depends(require_teacher)
):

    return {

        "history": get_audit_history(
            user["user_id"],
            session_id
        )
    }