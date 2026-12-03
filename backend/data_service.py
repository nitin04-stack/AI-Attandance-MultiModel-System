import json
import sqlite3

from database.db_manager import (
    get_connection,
    get_attendance_records,
    get_fusion_records
)


# ==========================================
# NORMALIZE ANALYTICS RECORD
# ==========================================

def normalize_record(record):

    record = dict(record)

    context = json.loads(
        record.get("context_json") or "{}"
    )

    if not isinstance(context, dict):
        context = {}

    scoring = context.get("scoring") or {}

    if not isinstance(scoring, dict):
        scoring = {}

    attendance = (
        context.get("attendance_summary") or {}
    )

    if not isinstance(attendance, dict):
        attendance = {}

    result = dict(context)

    for key in (

        "fusion_id",

        "session_id",

        "timestamp",

        "mode",

        "present_count"
    ):

        if record.get(key) is not None:

            result[key] = record[key]


    for key in (

        "activity_score",

        "activity_level",

        "feature_coverage",

        "modality_weights"
    ):

        if key in scoring:

            result[key] = scoring[key]


    if "total_presence_seconds" in attendance:

        result["total_presence_seconds"] = (
            attendance["total_presence_seconds"]
        )


    for key in (

        "insights",

        "recommendations",

        "limitations"
    ):

        if not isinstance(result.get(key), list):

            result[key] = []


    return result


# ==========================================
# GET LATEST ANALYTICS
# ==========================================

def get_latest_analytics(session_id=None):

    conn = get_connection()

    conn.row_factory = sqlite3.Row

    try:

        query = """
            SELECT *
            FROM fusion_analytics
        """

        parameters = []

        if session_id is not None:

            query += " WHERE session_id = ?"

            parameters.append(session_id)


        query += """
            ORDER BY fusion_id DESC
            LIMIT 1
        """

        row = conn.execute(

            query,

            parameters

        ).fetchone()


        if row is None:

            return {

                "type": "analytics",

                "status": "waiting_for_data",

                "data_available": False,

                "data": None
            }


        data = normalize_record(row)


        return {

            **data,

            "type": "analytics",

            "status": "data_available",

            "data_available": True,

            "data": data
        }

    finally:

        conn.close()


# ==========================================
# DATA SERVICE CLASS
# ==========================================

class DataService:


    # ======================================
    # ATTENDANCE RECORDS
    # ======================================

    def get_attendance(self, session_id=None):

        records = get_attendance_records(

            session_id=session_id
        )

        columns = [

            "name",

            "roll_no",

            "session_id",

            "date",

            "entry_time",

            "exit_time",

            "duration",

            "status"
        ]

        attendance = [

            dict(zip(columns, row))

            for row in records
        ]

        return {

            "total_records": len(attendance),

            "attendance": attendance
        }


    # ======================================
    # SAVED SESSIONS
    # ======================================

    def get_sessions(self):

        conn = get_connection()

        try:

            records = conn.execute(
                """
                SELECT session_id
                FROM attendance

                UNION

                SELECT session_id
                FROM fusion_analytics
                """
            ).fetchall()

            sessions = sorted(

                row[0]

                for row in records

                if row[0] is not None
            )

            return {

                "total_sessions": len(sessions),

                "sessions": sessions
            }

        finally:

            conn.close()


    # ======================================
    # SESSION ANALYTICS
    # ======================================

    def get_session_analytics(self, session_id):

        records = get_fusion_records(

            session_id=session_id
        )

        analytics = [

            normalize_record(record)

            for record in records
        ]

        analytics.sort(

            key=lambda item:

                item.get("window_id") or 0
        )

        return {

            "session_id": session_id,

            "total_windows": len(analytics),

            "analytics": analytics,

            "timeline": analytics
        }


    # ======================================
    # TEACHING RECOMMENDATIONS
    # ======================================

    def get_recommendations(self, session_id):

        result = self.get_session_analytics(
            session_id
        )

        recommendations = []

        for context in result["analytics"]:

            for item in context.get(
                "recommendations",
                []
            ):

                if isinstance(item, dict):

                    recommendations.append({

                        "window_id":

                            context.get("window_id"),

                        **item
                    })

                elif isinstance(item, str):

                    recommendations.append({

                        "window_id":

                            context.get("window_id"),

                        "type": "Insight",

                        "message": item
                    })


        return {

            "session_id": session_id,

            "total_recommendations":

                len(recommendations),

            "recommendations": recommendations
        }


    # ======================================
    # LATEST REAL-TIME DATA
    # ======================================

    def get_latest_analytics(self, session_id=None):

        return get_latest_analytics(session_id)


# ==========================================
# GLOBAL DATA SERVICE INSTANCE
# ==========================================

data_service = DataService()