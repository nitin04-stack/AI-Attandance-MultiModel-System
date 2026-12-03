import json

from statistics import mean

from database.db_manager import get_connection


METRIC_FIELDS = (

    "present_count",

    "observed_faces",

    "presence_ratio",

    "forward_ratio",

    "movement_ratio",

    "low_movement_ratio",

    "speech_ratio",

    "noise_ratio",

    "silence_ratio",

    "sound_level_dbfs",

    "feature_coverage"
)


# ==========================================
# GET NUMERIC METRIC
# ==========================================

def get_numeric_value(value):

    if isinstance(value, bool):
        return None

    if isinstance(value, (int, float)):

        import math

        if math.isfinite(value):

            return float(value)

    return None


# ==========================================
# BUILD CLASSROOM CONTEXT
# ==========================================

def build_classroom_context(session_id):

    conn = get_connection()

    try:

        rows = conn.execute(
            """
            SELECT
                timestamp,
                present_count,
                context_json

            FROM fusion_analytics

            WHERE session_id = ?

            ORDER BY fusion_id DESC

            LIMIT 240
            """,
            (session_id,)
        ).fetchall()

    finally:

        conn.close()


    if not rows:

        return {

            "data_available": False,

            "message":
                "No classroom analytics available."
        }


    rows = list(reversed(rows))

    observations = []


    for timestamp, present_count, context_json in rows:

        try:

            context = json.loads(
                context_json or "{}"
            )

        except (
            json.JSONDecodeError,
            TypeError
        ):

            context = {}


        if not isinstance(context, dict):

            context = {}


        observation = {}

        for field in METRIC_FIELDS:

            value = get_numeric_value(
                context.get(field)
            )

            if value is not None:

                observation[field] = value


        count = get_numeric_value(
            present_count
        )

        if count is not None:

            observation["present_count"] = count


        observations.append(observation)


    # ======================================
    # AGGREGATE SESSION METRICS
    # ======================================

    summary = {}


    for field in METRIC_FIELDS:

        values = [

            observation[field]

            for observation in observations

            if field in observation
        ]


        if values:

            summary[field] = {

                "average": round(
                    mean(values),
                    3
                ),

                "minimum": round(
                    min(values),
                    3
                ),

                "maximum": round(
                    max(values),
                    3
                ),

                "available_windows":
                    len(values)
            }


    return {

        "data_available": True,

        "analyzed_windows": len(
            observations
        ),

        "first_observation": rows[0][0],

        "last_observation": rows[-1][0],

        "metrics": summary,

        "limitations": [

            "Camera and audio observations "
            "are approximate.",

            "Head direction and movement do not "
            "measure learning or attention.",

            "Audio speech detection does not "
            "identify speakers.",

            "Missing measurements do not "
            "indicate poor performance.",

            "The analysis includes a maximum "
            "of 240 recent observation windows."
        ]
    }