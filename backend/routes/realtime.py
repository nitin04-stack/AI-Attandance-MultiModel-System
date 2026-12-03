from backend.origin_config import get_allowed_origins
import asyncio

from fastapi import (
    APIRouter,
    Depends,
    HTTPException,
    WebSocket,
    WebSocketDisconnect
)

from auth.security import decode_access_token

from auth.user_manager import get_user_by_id

from backend.routes.authentication import (
    require_teacher
)

from backend.session_access import (
    get_teacher_latest_analytics
)


router = APIRouter(
    tags=["Realtime Analytics"]
)


ALLOWED_ORIGINS = get_allowed_origins()


@router.get("/realtime/latest")
def latest_analytics(

    session_id: str | None = None,

    user: dict = Depends(require_teacher)
):

    return get_teacher_latest_analytics(

        teacher_id=user["user_id"],

        session_id=session_id
    )


def validate_teacher_token(token):

    if not isinstance(token, str):

        return None

    try:

        payload = decode_access_token(token)

        if not payload:

            return None

        user_id = int(payload["sub"])

        user = get_user_by_id(user_id)

    except (
        KeyError,
        ValueError,
        TypeError
    ):

        return None

    if not user:

        return None

    if not user["is_active"]:

        return None

    if user["role"] != "teacher":

        return None

    return user


@router.websocket("/ws/analytics")
async def analytics_websocket(
    websocket: WebSocket
):

    origin = websocket.headers.get(
        "origin"
    )

    if origin not in ALLOWED_ORIGINS:

        await websocket.close(code=1008)

        return

    await websocket.accept()

    try:

        auth_data = await asyncio.wait_for(

            websocket.receive_json(),

            timeout=5
        )

        if not isinstance(auth_data, dict):

            await websocket.close(code=1008)

            return

        token = auth_data.get("token")

        user = await asyncio.to_thread(

            validate_teacher_token,

            token
        )

        if not user:

            await websocket.close(code=1008)

            return

        session_id = websocket.query_params.get(
            "session_id"
        )

        teacher_id = user["user_id"]

        await websocket.send_json({

            "type": "auth",

            "status": "authenticated"
        })

        last_data = None

        while True:

            user = await asyncio.to_thread(

                validate_teacher_token,

                token
            )

            if not user:

                await websocket.close(code=1008)

                break

            try:

                data = await asyncio.to_thread(

                    get_teacher_latest_analytics,

                    teacher_id,

                    session_id
                )

            except HTTPException:

                await websocket.close(code=1008)

                break

            if data != last_data:

                await websocket.send_json(data)

                last_data = data

            try:

                await asyncio.wait_for(

                    websocket.receive_text(),

                    timeout=1
                )

            except asyncio.TimeoutError:

                pass

    except WebSocketDisconnect:

        pass

    except (
        asyncio.TimeoutError,
        ValueError
    ):

        try:

            await websocket.close(code=1008)

        except RuntimeError:

            pass

    finally:

        print("Teacher dashboard disconnected")