import time
import math

from datetime import datetime

from config import (
    ENGAGEMENT_SAMPLE_INTERVAL,
    ENGAGEMENT_WINDOW_SECONDS,
    LOW_MOVEMENT_THRESHOLD,
    LOW_MOVEMENT_SECONDS
)

from database.db_manager import save_engagement


class EngagementAgent:

    def __init__(self, session_id):

        self.session_id = session_id

        self.previous_faces = {}

        self.samples = []

        self.last_sample = 0

        self.window_start = time.monotonic()

        self.current_metrics = None


    def should_sample(self):

        now = time.monotonic()

        if (
            now - self.last_sample
            >= ENGAGEMENT_SAMPLE_INTERVAL
        ):

            self.last_sample = now

            return True

        return False


    def analyze(self, observations):

        now = time.monotonic()

        forward_count = 0

        moving_count = 0

        low_movement_count = 0

        comparable_count = 0

        active_ids = set()

        for student_id, pose in observations:

            if pose is None:
                continue

            active_ids.add(student_id)

            if pose["direction"] == "Forward-facing":

                forward_count += 1

            current = (
                pose["nose_x"],
                pose["nose_y"]
            )

            previous = self.previous_faces.get(
                student_id
            )

            low_since = now

            if previous is not None:

                comparable_count += 1

                movement = math.dist(
                    current,
                    previous["position"]
                )

                normalized_movement = (
                    movement /
                    max(pose["face_width"], 1)
                )

                if (
                    normalized_movement
                    >= LOW_MOVEMENT_THRESHOLD
                ):

                    moving_count += 1

                else:

                    low_since = previous["low_since"]

                    if (
                        now - low_since
                        >= LOW_MOVEMENT_SECONDS
                    ):

                        low_movement_count += 1

            self.previous_faces[student_id] = {
                "position": current,
                "low_since": low_since
            }


        # Remove students no longer observed
        self.previous_faces = {
            student_id: state
            for student_id, state
            in self.previous_faces.items()
            if student_id in active_ids
        }

        total = len(active_ids)

        if total == 0:

            self.current_metrics = None

            self.save_if_needed()

            return None

        metrics = {
            "observed_faces": total,

            "forward_ratio": round(
                forward_count / total * 100, 2
            ),

            "movement_ratio": (
                round(
                    moving_count /
                    comparable_count * 100, 2
                )
                if comparable_count else None
            ),

            "low_movement_ratio": (
                round(
                    low_movement_count /
                    comparable_count * 100, 2
                )
                if comparable_count else None
            )
        }

        self.current_metrics = metrics

        self.samples.append(metrics)

        self.save_if_needed()

        return metrics


    def save_if_needed(self):

        now = time.monotonic()

        if (
            now - self.window_start
            >= ENGAGEMENT_WINDOW_SECONDS
        ):

            self.save_window()

            self.window_start = now


    def save_window(self):

        if not self.samples:
            return

        def average(key):

            values = [
                sample[key]
                for sample in self.samples
                if sample[key] is not None
            ]

            if not values:
                return None

            return round(
                sum(values) / len(values), 2
            )

        save_engagement(
            session_id=self.session_id,

            timestamp=datetime.now().isoformat(
                timespec="seconds"
            ),

            observed_faces=max(
                sample["observed_faces"]
                for sample in self.samples
            ),

            forward_ratio=average("forward_ratio"),

            movement_ratio=average("movement_ratio"),

            low_movement_ratio=average(
                "low_movement_ratio"
            )
        )

        self.samples.clear()


    def end_session(self):

        self.save_window()

        print("Visual activity analytics saved")