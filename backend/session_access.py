from fastapi import HTTPException

from database.db_manager import get_connection

from backend.data_service import get_latest_analytics


def get_owned_session_ids(teacher_id):

    conn = get_connection()

    try:

        records = conn.execute(
            """
            SELECT engine_session_id
            FROM academic_sessions
            WHERE teacher_id = ?
              AND engine_session_id IS NOT NULL
            """,
            (teacher_id,)
        ).fetchall()

        return {
            row[0]
            for row in records
        }

    finally:

        conn.close()


def require_session_access(session_id, teacher_id):

    allowed = get_owned_session_ids(
        teacher_id
    )

    if session_id not in allowed:

        raise HTTPException(
            status_code=404,
            detail="Session not found"
        )

    return True


def get_teacher_latest_analytics(
    teacher_id,
    session_id=None
):

    if session_id is not None:

        require_session_access(
            session_id,
            teacher_id
        )

        return get_latest_analytics(
            session_id
        )

    conn = get_connection()

    try:

        row = conn.execute(
            """
            SELECT f.session_id
            FROM fusion_analytics AS f
            JOIN academic_sessions AS a
              ON a.engine_session_id = f.session_id
            WHERE a.teacher_id = ?
            ORDER BY f.fusion_id DESC
            LIMIT 1
            """,
            (teacher_id,)
        ).fetchone()

    finally:

        conn.close()

    if row is None:

        return {

            "type": "analytics",

            "status": "waiting_for_data",

            "data_available": False,

            "data": None
        }

    require_session_access(
        row[0],
        teacher_id
    )

    return get_latest_analytics(
        row[0]
    )