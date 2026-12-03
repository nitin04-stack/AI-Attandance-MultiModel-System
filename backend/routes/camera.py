import time

from fastapi import APIRouter, HTTPException
from fastapi.responses import Response

from backend.session_manager import session_manager
from fastapi import Depends, HTTPException

from backend.routes.authentication import (
    require_teacher
)

router = APIRouter(
    prefix="/camera",
    tags=["Camera Streaming"]
)

def require_camera_owner(

    user: dict = Depends(require_teacher)

):

    status = session_manager.get_status(
        teacher_id=user["user_id"]
    )

    if status["owned_by_other_teacher"]:

        raise HTTPException(

            status_code=403,

            detail="Camera belongs to another teacher's session"
        )

    return user


@router.get("/status")
def camera_status():

    path = session_manager.get_frame_path()

    available = False

    if path is not None:

        try:

            available = (
                time.time() - path.stat().st_mtime
            ) < 5

        except OSError:

            available = False

    return {
        "available": available,
        "stream_url": "/camera/frame"
    }


@router.get("/frame",dependencies=[Depends(require_camera_owner)])
def get_camera_frame():

    path = session_manager.get_frame_path()

    if path is None:

        raise HTTPException(
            status_code=404,
            detail="Camera session not active"
        )

    try:

        age = time.time() - path.stat().st_mtime

        if age > 5:

            raise HTTPException(
                status_code=503,
                detail="Waiting for fresh frame"
            )

        frame = path.read_bytes()

        if not frame:

            raise HTTPException(
                status_code=503,
                detail="Frame unavailable"
            )

        return Response(

            content=frame,

            media_type="image/jpeg",

            headers={
                "Cache-Control": "no-store, no-cache",
                "Pragma": "no-cache",
                "Expires": "0"
            }
        )

    except OSError:

        raise HTTPException(
            status_code=503,
            detail="Waiting for camera frame"
        )