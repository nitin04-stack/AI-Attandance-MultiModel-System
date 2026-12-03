from backend.origin_config import get_allowed_origins
from fastapi import (
    APIRouter,
    Depends,
    HTTPException,
    Request
)

from pydantic import BaseModel, Field

from backend.session_manager import session_manager

from backend.routes.authentication import (
    require_teacher
)


router = APIRouter(

    prefix="/session",

    tags=["Session Control"]
)


ALLOWED_ORIGINS = get_allowed_origins()


# ======================================
# VALIDATE CONTROL REQUEST
# ======================================

def check_control_request(request: Request):

    origin = request.headers.get("origin")

    if origin and origin not in ALLOWED_ORIGINS:

        raise HTTPException(

            status_code=403,

            detail="Origin not allowed"
        )

    if request.headers.get(
        "X-Session-Control"
    ) != "local":

        raise HTTPException(

            status_code=403,

            detail="Invalid session control request"
        )


# ======================================
# START SESSION REQUEST
# ======================================

class SessionStartRequest(BaseModel):

    classroom_id: int = Field(gt=0)

    subject_id: int = Field(gt=0)


# ======================================
# START SESSION
# ======================================

@router.post("/start")
def start_session(

    data: SessionStartRequest,

    request: Request,

    user: dict = Depends(require_teacher)

):

    check_control_request(request)

    try:

        return session_manager.start_session(

            classroom_id=data.classroom_id,

            subject_id=data.subject_id,

            teacher_id=user["user_id"]
        )

    except ValueError as error:

        raise HTTPException(

            status_code=400,

            detail=str(error)
        )

    except RuntimeError as error:

        raise HTTPException(

            status_code=409,

            detail=str(error)
        )

    except OSError:

        raise HTTPException(

            status_code=500,

            detail="Unable to start AI engine"
        )


# ======================================
# STOP SESSION
# ======================================

@router.post("/stop")
def stop_session(

    request: Request,

    user: dict = Depends(require_teacher)

):

    check_control_request(request)

    try:

        return session_manager.stop_session(

            teacher_id=user["user_id"]
        )

    except PermissionError as error:

        raise HTTPException(

            status_code=403,

            detail=str(error)
        )


# ======================================
# GET SESSION STATUS
# ======================================

@router.get("/status")
def get_session_status(

    user: dict = Depends(require_teacher)

):

    return session_manager.get_status(

        teacher_id=user["user_id"]
    )