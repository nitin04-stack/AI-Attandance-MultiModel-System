import json
import math

from collections import defaultdict
from datetime import datetime

from config import (
    SYNC_WINDOW_SECONDS,
    MAX_OBSERVATION_GAP,
    LOW_MOVEMENT_THRESHOLD,
    LOW_MOVEMENT_SECONDS,
    EXPECTED_STUDENT_COUNT
)

from agents.attendance_agent import AttendanceAgent
from agents.recommendations_engine import RecommendationsEngine

from audio.audio_features import AudioFeatureExtractor

from fusion.synchronizer import MultimodalSynchronizer
from fusion.feature_aggregator import FeatureAggregator

from analytics.student_metrics import StudentMetrics
from analytics.analytics_service import AnalyticsService

from database.db_manager import (
    initialize_database,
    initialize_fusion_table,
    save_fusion_record
)


class SessionController:

    def __init__(
        self,
        session_start,
        expected_student_count=None
    ):

        self.expected_student_count = (
            expected_student_count
            if expected_student_count is not None
            else EXPECTED_STUDENT_COUNT
        )


        initialize_database()
        initialize_fusion_table()

        # Initialize all modules
        self.attendance = AttendanceAgent()

        self.session_id = self.attendance.session_id

        self.synchronizer = MultimodalSynchronizer(
            session_start
        )

        self.aggregator = FeatureAggregator()

        self.recommendations = RecommendationsEngine()

        self.audio_extractor = AudioFeatureExtractor()

        self.student_metrics = StudentMetrics(
            self.session_id
        )

        self.analytics = AnalyticsService()

        # Session state
        self.current_context = None

        self.current_recommendations = []

        self.previous_timestamp = None

        self.previous_visible = {}

        self.pose_history = {}

        self.window_presence = defaultdict(
            lambda: defaultdict(float)
        )

        self.window_movements = defaultdict(
            lambda: defaultdict(list)
        )

        print("Session Controller initialized")
        print("All AI modules connected")


    # =====================================
    # Attendance Processing
    # =====================================

    def update_attendance(
        self, observations, timestamp
    ):

        visible = self.attendance.update_frame(
            observations,
            timestamp=timestamp
        )

        current = {
            student_id: data["track_id"]
            for student_id, data in visible.items()
        }

        if self.previous_timestamp is not None:

            gap = timestamp - self.previous_timestamp

            if 0 < gap <= MAX_OBSERVATION_GAP:

                for student_id, track_id in current.items():

                    if self.previous_visible.get(
                        student_id
                    ) != track_id:

                        continue

                    start = self.previous_timestamp

                    while start < timestamp:

                        window_id = int(
                            start // SYNC_WINDOW_SECONDS
                        )

                        end = min(
                            timestamp,
                            (window_id + 1)
                            * SYNC_WINDOW_SECONDS
                        )

                        self.window_presence[
                            window_id
                        ][student_id] += end - start

                        # Preserve presence-only windows
                        self.synchronizer.windows[window_id]

                        start = end

        self.previous_visible = current

        self.previous_timestamp = timestamp

        return visible


    # =====================================
    # Visual Activity Processing
    # =====================================

    def update_visual(
        self, observations, timestamp
    ):

        forward = 0
        moving = 0
        low_movement = 0
        comparable = 0

        active = set()

        window_id = int(
            timestamp // SYNC_WINDOW_SECONDS
        )

        for student_id, pose in observations:

            if pose is None:
                continue

            if student_id in active:
                continue

            active.add(student_id)

            if pose["direction"] == "Forward-facing":

                forward += 1

            point = (
                pose["nose_x"],
                pose["nose_y"]
            )

            previous = self.pose_history.get(
                student_id
            )

            low_since = timestamp

            if previous is not None:

                gap = timestamp - previous["time"]

                if 0 < gap <= MAX_OBSERVATION_GAP:

                    comparable += 1

                    displacement = math.dist(
                        point,
                        previous["point"]
                    )

                    movement = displacement / max(
                        pose["face_width"], 1
                    )

                    is_moving = (
                        movement >= LOW_MOVEMENT_THRESHOLD
                    )

                    if is_moving:

                        moving += 1

                    else:

                        low_since = previous["low_since"]

                    is_low = (
                        not is_moving
                        and timestamp - low_since
                        >= LOW_MOVEMENT_SECONDS
                    )

                    if is_low:

                        low_movement += 1

                    self.window_movements[
                        window_id
                    ][student_id].append(
                        (int(is_moving), int(is_low))
                    )

            self.pose_history[student_id] = {
                "point": point,
                "time": timestamp,
                "low_since": low_since
            }

        # Remove unobserved students
        self.pose_history = {
            sid: data
            for sid, data in self.pose_history.items()
            if sid in active
        }

        total = len(active)

        if total == 0:

            return None

        metrics = {

            "observed_faces": total,

            "forward_ratio":
                forward / total * 100,

            "movement_ratio": (
                moving / comparable * 100
                if comparable else None
            ),

            "low_movement_ratio": (
                low_movement / comparable * 100
                if comparable else None
            )
        }

        self.synchronizer.add_visual(
            metrics,
            timestamp
        )

        return metrics


    # =====================================
    # Audio Processing
    # =====================================

    def update_audio(self, segment):

        features = (
            self.audio_extractor.extract_features(
                segment["waveform"]
            )
        )

        if features is not None:

            self.synchronizer.add_audio(
                features,
                segment["start_time"],
                segment["end_time"]
            )

        return features


    # =====================================
    # Process Multimodal Window
    # =====================================

    def process_window(self, window):

        window_id = window["window_id"]

        start = window["start_time"]

        end = window["end_time"]

        duration = end - start

        if duration <= 0:

            return None

        presence = self.window_presence.pop(
            window_id, {}
        )

        movements = self.window_movements.pop(
            window_id, {}
        )

        # Save individual student observations
        for student_id in set(presence) | set(movements):

            visible_seconds = min(
                duration,
                presence.get(student_id, 0)
            )

            samples = movements.get(
                student_id, []
            )

            movement_ratio = None

            low_ratio = None

            if samples and visible_seconds > 0:

                movement_ratio = (
                    sum(s[0] for s in samples)
                    / len(samples) * 100
                )

                low_ratio = (
                    sum(s[1] for s in samples)
                    / len(samples) * 100
                )

            self.student_metrics.record_window(

                student_id=student_id,

                window_id=window_id,

                start_time=start,

                end_time=end,

                visible_seconds=visible_seconds,

                movement_ratio=movement_ratio,

                low_movement_ratio=low_ratio
            )

        # Classroom presence coverage
        presence_ratio = None

        if self.expected_student_count and presence:

            coverage = (
                sum(presence.values())
                / (
                    self.expected_student_count
                    * duration
                )
                * 100
            )

            if 0 <= coverage <= 100:

                presence_ratio = coverage

        students = self.attendance.students

        total_presence = sum(

            data["duration"]

            for data in students.values()
        )

        attendance_data = {

            "present_count":
                self.attendance.get_present_count(),

            "total_presence_seconds":
                total_presence,

            "average_presence_seconds": (
                total_presence / len(students)
                if students else None
            ),

            "presence_ratio": presence_ratio
        }

        previous = self.current_context

        # Multimodal feature aggregation
        context = self.aggregator.aggregate(
            window,
            attendance_data
        )

        if context is None:

            return None

        # Temporal analysis
        summary = (
            self.aggregator.temporal_analyzer
            .get_summary()
        )

        # Teaching recommendations
        recommendations = (
            self.recommendations
            .generate_realtime_recommendations(

                session_status=context,

                previous_context=previous,

                temporal_summary=summary,

                now=end
            )
        )

        context["session_id"] = self.session_id

        context["timestamp"] = (
            datetime.now().isoformat(
                timespec="seconds"
            )
        )

        context["recommendations"] = recommendations

        # Save fused data
        save_fusion_record(

            session_id=self.session_id,

            timestamp=context["timestamp"],

            mode=context["mode"],

            present_count=context["present_count"],

            visual_id=None,

            audio_id=None,

            context_json=json.dumps(context, allow_nan=False)
        )

        self.current_context = context

        self.current_recommendations = recommendations

        print("\n---------------------------")

        print(f"Window: {window_id}")

        print(f'Mode: {context["mode"]}')

        print(
            "Present:",
            context["present_count"]
        )

        print(
            "Activity score:",
            context["scoring"]["activity_score"]
        )

        print(
            "Speech:",
            context["speech_ratio"]
        )

        print(
            "Noise:",
            context["noise_ratio"]
        )

        for recommendation in recommendations:

            print(
                "Suggestion:",
                recommendation["message"]
            )

        return context


    # =====================================
    # Process Completed Windows
    # =====================================

    def process_ready_windows(self, watermark):

        windows = (
            self.synchronizer.get_ready_windows(
                watermark
            )
        )

        results = []

        for window in windows:

            context = self.process_window(window)

            if context is not None:

                results.append(context)

        return results


    # =====================================
    # End Session
    # =====================================

    def finish(self, session_end):

        remaining_windows = (
            self.synchronizer.flush(
                session_end
            )
        )

        for window in remaining_windows:

            self.process_window(window)

        self.attendance.end_session()

        summary = (
            self.aggregator.temporal_analyzer
            .get_summary()
        )

        print("\n===== SESSION SUMMARY =====")

        print("Session ID:", self.session_id)

        print(
            "Present students:",
            self.attendance.get_present_count()
        )

        print(
            "Activity windows:",
            summary.get("total_windows", 0)
        )

        print(
            "Average activity:",
            summary.get("average_activity_score")
        )

        print("Session processing completed")

        return summary