from fastapi import APIRouter

from backend.data_service import data_service


router = APIRouter(
    prefix="/analytics",
    tags=["Analytics"]
)


@router.get("/sessions")
def get_sessions():

    return data_service.get_sessions()


@router.get("/session/{session_id}")
def session_analytics(session_id: str):

    return data_service.get_session_analytics(
        session_id
    )


@router.get("/recommendations/{session_id}")
def recommendations(session_id: str):

    return data_service.get_recommendations(
        session_id
    )


@router.get("/timeline/{session_id}")
def activity_timeline(session_id: str):

    result = data_service.get_session_analytics(
        session_id
    )

    timeline = []

    for context in result["analytics"]:

        scoring = context.get("scoring") or {}

        timeline.append({

            "window_id":
                context.get("window_id"),

            "start_time":
                context.get("start_time"),

            "end_time":
                context.get("end_time"),

            "mode":
                context.get("mode"),

            "present_count":
                context.get("present_count", 0),

            "activity_score":
                scoring.get("activity_score"),

            "activity_level":
                scoring.get("activity_level"),

            "feature_coverage":
                scoring.get("feature_coverage"),

            "speech_ratio":
                context.get("speech_ratio"),

            "noise_ratio":
                context.get("noise_ratio"),

            "movement_ratio":
                context.get("movement_ratio")
        })

    return {

        "session_id": session_id,

        "total_windows": len(timeline),

        "timeline": timeline
    }