from typing import Optional

from fastapi import APIRouter

from backend.data_service import data_service


router = APIRouter(
    prefix="/attendance",
    tags=["Attendance"]
)


@router.get("/")
def attendance_records(
    session_id: Optional[str] = None
):

    return data_service.get_attendance(
        session_id
    )


@router.get("/summary")
def attendance_summary(
    session_id: Optional[str] = None
):

    result = data_service.get_attendance(
        session_id
    )

    records = result["attendance"]

    present = [
        row for row in records
        if row["status"] == "Present"
    ]

    unique_students = {

        row["roll_no"]

        for row in present
    }

    total_duration = sum(

        float(row["duration"] or 0)

        for row in present
    )

    return {

        "session_id": session_id,

        "total_records": len(records),

        "present_records": len(present),

        "unique_present_students":
            len(unique_students),

        "total_presence_seconds":
            round(total_duration, 2),

        "recognition_model":
            "DeepFace VGG-Face"
    }