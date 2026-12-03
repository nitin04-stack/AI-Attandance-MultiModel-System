from datetime import date

from typing import Literal, Optional

from fastapi import (
    APIRouter,
    Depends,
    HTTPException,
    Query
)

from fastapi.responses import Response

from backend.routes.authentication import (
    get_current_user
)

from reports.report_service import (
    get_attendance_report
)

from reports.export_service import (
    generate_csv,
    generate_pdf
)


router = APIRouter(

    prefix="/reports",

    tags=["Attendance Reports"]
)


# ==========================================
# DOWNLOAD ATTENDANCE REPORT
# ==========================================

@router.get("/download")
def download_report(

    file_format: Literal[
        "csv",
        "pdf"
    ] = "pdf",

    report_type: Literal[
        "summary",
        "history"
    ] = "summary",

    classroom_id: Optional[int] = Query(
        default=None,
        gt=0
    ),

    subject_id: Optional[int] = Query(
        default=None,
        gt=0
    ),

    student_id: Optional[int] = Query(
        default=None,
        gt=0
    ),

    start_date: Optional[date] = None,

    end_date: Optional[date] = None,

    user: dict = Depends(
        get_current_user
    )

):

    try:

        report = get_attendance_report(

            user=user,

            classroom_id=classroom_id,

            subject_id=subject_id,

            student_id=student_id,

            start_date=start_date,

            end_date=end_date
        )

    except PermissionError as error:

        raise HTTPException(

            status_code=403,

            detail=str(error)
        )

    except ValueError as error:

        raise HTTPException(

            status_code=400,

            detail=str(error)
        )


    # CHECK AVAILABLE ATTENDANCE RECORDS

    if not report["history"]:

        raise HTTPException(

            status_code=404,

            detail=(
                "No finalized attendance records "
                "found for selected filters"
            )
        )


    # GENERATE CSV OR PDF REPORT

    if file_format == "csv":

        content = generate_csv(

            report,

            report_type
        )

        media_type = "text/csv; charset=utf-8"

    else:

        content = generate_pdf(

            report,

            report_type
        )

        media_type = "application/pdf"


    # GENERATE FILE NAME

    filename = (

        f"attendance_{report_type}"

        f".{file_format}"
    )


    # RETURN DOWNLOADABLE REPORT

    return Response(

        content=content,

        media_type=media_type,

        headers={

            "Content-Disposition":

                f'attachment; filename="{filename}"',

            "Cache-Control":

                "no-store",

            "X-Content-Type-Options":

                "nosniff"
        }
    )