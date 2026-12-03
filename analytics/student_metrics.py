import math

from database.db_manager import (
    initialize_student_metrics_table,
    save_student_metrics
)


class StudentMetrics:

    def __init__(self, session_id):

        self.session_id = session_id

        initialize_student_metrics_table()


    def validate_ratio(self, value):

        if value is None:
            return None

        value = float(value)

        if not math.isfinite(value):
            raise ValueError("Invalid ratio")

        if not 0 <= value <= 100:
            raise ValueError(
                "Ratio must be between 0 and 100"
            )

        return round(value, 2)


    def record_window(
        self,
        student_id,
        window_id,
        start_time,
        end_time,
        visible_seconds,
        movement_ratio=None,
        low_movement_ratio=None
    ):

        duration = end_time - start_time

        if not all(
            math.isfinite(v)
            for v in (
                start_time,
                end_time,
                visible_seconds
            )
        ):
            raise ValueError("Invalid time values")

        if duration <= 0:
            raise ValueError(
                "Invalid window duration"
            )

        if not 0 <= visible_seconds <= duration:
            raise ValueError(
                "Invalid visible duration"
            )

        # Calculate observed presence coverage
        presence_ratio = (
            visible_seconds / duration * 100
        )

        if visible_seconds == 0:

            movement_ratio = None

            low_movement_ratio = None

        metrics = {

            "session_id": self.session_id,

            "student_id": student_id,

            "window_id": window_id,

            "start_time": start_time,

            "end_time": end_time,

            "visible_seconds": round(
                visible_seconds, 4
            ),

            "presence_ratio": round(
                presence_ratio, 2
            ),

            "movement_ratio":
                self.validate_ratio(
                    movement_ratio
                ),

            "low_movement_ratio":
                self.validate_ratio(
                    low_movement_ratio
                )
        }

        save_student_metrics(**metrics)

        return metrics