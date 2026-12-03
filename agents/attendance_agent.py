import time
import uuid
import math

from datetime import datetime

from config import (
    MIN_PRESENCE_SECONDS,
    SAVE_INTERVAL_SECONDS,
    MAX_OBSERVATION_GAP
)

from database.db_manager import save_attendance


class AttendanceAgent:

    def __init__(self):

        self.session_id = uuid.uuid4().hex

        self.session_date = datetime.now().strftime(
            "%Y-%m-%d"
        )

        self.students = {}

        self.previous_visible = set()

        self.previous_timestamp = None

        self.session_closed = False

        print("Attendance session started")

        print(
            f"Session ID: {self.session_id}"
        )

    # ==========================================
    # UPDATE ATTENDANCE OBSERVATIONS
    # ==========================================

    def update_frame(self, observations, timestamp=None):

        if self.session_closed:

            raise RuntimeError(
                "Attendance session is already closed"
            )

        if timestamp is None:

            timestamp = time.monotonic()

        timestamp = float(timestamp)

        if not math.isfinite(timestamp):

            raise ValueError(
                "Invalid observation timestamp"
            )

        wall_time = datetime.now().strftime(
            "%Y-%m-%d %H:%M:%S"
        )

        visible = {}

        track_owners = {}

        conflicts = set()

        # ======================================
        # VALIDATE STUDENT IDENTITIES
        # ======================================

        for observation in observations:

            student_id = observation.get(
                "student_id"
            )

            track_id = observation.get(
                "track_id"
            )

            if student_id is None or track_id is None:

                continue

            try:

                student_id = int(student_id)

                track_id = int(track_id)

            except (TypeError, ValueError, OverflowError):

                continue

            if student_id <= 0 or track_id < 0:

                continue

            # Reject one student appearing on
            # multiple detected tracks

            if student_id in visible:

                conflicts.add(student_id)

            # Reject multiple students appearing
            # under the same tracking ID

            if track_id in track_owners:

                previous_owner = track_owners[
                    track_id
                ]

                if previous_owner != student_id:

                    conflicts.add(previous_owner)

                    conflicts.add(student_id)

            visible[student_id] = track_id

            track_owners[track_id] = student_id

        for student_id in conflicts:

            visible.pop(student_id, None)

        current_visible = set(visible)

        # ======================================
        # CALCULATE ELAPSED TIME
        # ======================================

        elapsed = 0.0

        if self.previous_timestamp is not None:

            elapsed = (
                timestamp
                - self.previous_timestamp
            )

            if elapsed < 0:

                raise ValueError(
                    "Observation timestamps must be ordered"
                )

        valid_interval = (
            0 < elapsed <= MAX_OBSERVATION_GAP
        )

        # ======================================
        # UPDATE STUDENT ATTENDANCE
        # ======================================

        for student_id, track_id in visible.items():

            if student_id not in self.students:

                self.students[student_id] = {

                    "student_id": student_id,

                    "track_id": track_id,

                    "entry_time": wall_time,

                    "last_seen_time": wall_time,

                    "duration": 0.0,

                    "marked": False,

                    "last_saved": None
                }

                print(
                    f"Student observed: {student_id}"
                )

            student = self.students[student_id]

            # Count only continuous verified observations

            if (
                valid_interval
                and student_id in self.previous_visible
                and student["track_id"] == track_id
            ):

                student["duration"] += elapsed

            student["track_id"] = track_id

            student["last_seen_time"] = wall_time

            # ==================================
            # MARK ATTENDANCE
            # ==================================

            if (
                not student["marked"]
                and student["duration"] + 1e-9
                >= MIN_PRESENCE_SECONDS
            ):

                self.save_record(student_id)

                student["marked"] = True

                print(
                    f"Attendance marked: "
                    f"{student_id} | "
                    f"Duration: "
                    f"{student['duration']:.2f}s"
                )

            # ==================================
            # PERIODIC DATABASE UPDATE
            # ==================================

            if student["marked"]:

                now = time.monotonic()

                last_saved = student["last_saved"]

                if (
                    last_saved is None
                    or now - last_saved
                    >= SAVE_INTERVAL_SECONDS
                ):

                    self.save_record(student_id)

        self.previous_visible = current_visible

        self.previous_timestamp = timestamp

        return {

            student_id: self.students[student_id]

            for student_id in current_visible
        }

    # ==========================================
    # SAVE ATTENDANCE
    # ==========================================

    def save_record(self, student_id):

        student = self.students.get(student_id)

        if student is None:

            raise ValueError(
                "Student observation not found"
            )

        duration = float(student["duration"])

        if not math.isfinite(duration) or duration < 0:

            raise ValueError(
                "Invalid attendance duration"
            )

        save_attendance(

            student_id=student_id,

            session_id=self.session_id,

            date=self.session_date,

            entry_time=student["entry_time"],

            exit_time=student["last_seen_time"],

            duration=round(duration, 2)
        )

        student["last_saved"] = time.monotonic()

    # ==========================================
    # GET STUDENT STATUS
    # ==========================================

    def get_student_status(self, student_id):

        return self.students.get(student_id)

    # ==========================================
    # GET PRESENT COUNT
    # ==========================================

    def get_present_count(self):

        return sum(

            1

            for student in self.students.values()

            if student["marked"]
        )

    # ==========================================
    # END SESSION
    # ==========================================

    def end_session(self):

        if self.session_closed:

            return

        for student_id, student in self.students.items():

            if student["marked"]:

                self.save_record(student_id)

        self.previous_visible.clear()

        self.previous_timestamp = None

        self.session_closed = True

        print("\nAttendance session completed")

        print(
            f"Total students present: "
            f"{self.get_present_count()}"
        )

        print(
            f"Session ID: {self.session_id}"
        )