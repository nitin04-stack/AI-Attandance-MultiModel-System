from database.db_manager import (
    get_connection,
    get_student_metrics
)


class AnalyticsService:

    def get_attendance(self, session_id, student_id):

        conn = get_connection()

        conn.row_factory = __import__(
            "sqlite3"
        ).Row

        try:

            record = conn.execute("""
                SELECT
                    students.name,
                    students.roll_no,
                    attendance.session_id,
                    attendance.date,
                    attendance.entry_time,
                    attendance.exit_time,
                    attendance.duration,
                    attendance.status

                FROM attendance

                JOIN students
                ON attendance.student_id =
                   students.student_id

                WHERE attendance.session_id = ?
                AND attendance.student_id = ?

            """, (
                session_id,
                student_id
            )).fetchone()

            return (
                dict(record)
                if record is not None
                else None
            )

        finally:

            conn.close()


    def get_session_trends(
        self,
        session_id,
        student_id
    ):

        records = get_student_metrics(
            session_id,
            student_id
        )

        timeline = []

        for record in records:

            timeline.append({

                "window_id": record["window_id"],

                "start_time": record["start_time"],

                "end_time": record["end_time"],

                "visible_seconds":
                    record["visible_seconds"],

                "presence_ratio":
                    record["presence_ratio"],

                "movement_ratio":
                    record["movement_ratio"],

                "low_movement_ratio":
                    record["low_movement_ratio"]
            })

        return timeline


    def get_student_summary(
        self,
        session_id,
        student_id
    ):

        attendance = self.get_attendance(
            session_id,
            student_id
        )

        timeline = self.get_session_trends(
            session_id,
            student_id
        )

        if not timeline:

            return {

                "student_id": student_id,

                "session_id": session_id,

                "attendance": attendance,

                "status":
                    "No individual activity data",

                "timeline": []
            }

        total_visible = sum(
            record["visible_seconds"]
            for record in timeline
        )

        analyzed_duration = sum(

            record["end_time"]
            - record["start_time"]

            for record in timeline
        )

        presence_coverage = (

            total_visible / analyzed_duration * 100

            if analyzed_duration > 0
            else None
        )

        def average(key):

            values = [

                record[key]

                for record in timeline

                if record[key] is not None
            ]

            if not values:
                return None

            return round(
                sum(values) / len(values), 2
            )

        highest_presence = max(

            timeline,

            key=lambda record:
                record["presence_ratio"]
        )

        lowest_presence = min(

            timeline,

            key=lambda record:
                record["presence_ratio"]
        )

        reflections = []

        if presence_coverage is not None:

            if presence_coverage < 70:

                reflections.append(
                    "Review intervals with limited "
                    "visual observations. Camera "
                    "coverage may have affected "
                    "the measurements."
                )

            else:

                reflections.append(
                    "Your presence was observed "
                    "throughout much of the "
                    "analyzed session."
                )

        reflections.append(
            "Use the timeline alongside your own "
            "reflection on classroom activities."
        )

        return {

            "student_id": student_id,

            "session_id": session_id,

            "attendance": attendance,

            "total_observed_seconds": round(
                total_visible, 2
            ),

            "analyzed_duration_seconds": round(
                analyzed_duration, 2
            ),

            "presence_coverage": (
                round(presence_coverage, 2)
                if presence_coverage is not None
                else None
            ),

            "average_movement_ratio":
                average("movement_ratio"),

            "average_low_movement_ratio":
                average("low_movement_ratio"),

            "highest_presence_window":
                highest_presence,

            "lowest_presence_window":
                lowest_presence,

            "reflections": reflections,

            "timeline": timeline,

            "limitations":
                "Observable activity does not "
                "establish actual attention, "
                "understanding or academic ability."
        }