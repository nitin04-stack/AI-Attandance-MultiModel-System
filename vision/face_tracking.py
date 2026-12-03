import time
import math
import numpy as np

from datetime import datetime

from scipy.optimize import linear_sum_assignment

from config import (
    TRACKING_MAX_DISTANCE,
    TRACKING_MAX_MISSING_SECONDS
)


class FaceTracker:

    def __init__(self):

        self.next_id = 1

        self.tracks = {}

        self.previous_timestamp = None

    # ==========================================
    # CALCULATE CENTROID
    # ==========================================

    def get_centroid(self, face_box):

        x, y, w, h = face_box

        return (
            x + w // 2,
            y + h // 2
        )

    # ==========================================
    # CALCULATE BOUNDING BOX OVERLAP
    # ==========================================

    def calculate_iou(self, box1, box2):

        x1, y1, w1, h1 = box1

        x2, y2, w2, h2 = box2

        left = max(x1, x2)

        top = max(y1, y2)

        right = min(
            x1 + w1,
            x2 + w2
        )

        bottom = min(
            y1 + h1,
            y2 + h2
        )

        intersection = (
            max(0, right - left)
            * max(0, bottom - top)
        )

        union = (
            w1 * h1
            + w2 * h2
            - intersection
        )

        if union <= 0:

            return 0.0

        return intersection / union

    # ==========================================
    # REGISTER NEW FACE TRACK
    # ==========================================

    def register(self, face_box, now):

        track_id = self.next_id

        self.next_id += 1

        self.tracks[track_id] = {

            "track_id": track_id,

            "centroid": self.get_centroid(face_box),

            "bbox": face_box,

            "velocity": (0.0, 0.0),

            "first_seen": now,

            "last_seen": now
        }

        return track_id

    # ==========================================
    # UPDATE EXISTING TRACK
    # ==========================================

    def update_track(
        self,
        track_id,
        face_box,
        centroid,
        now
    ):

        track = self.tracks[track_id]

        elapsed = max(
            now - track["last_seen"],
            0.001
        )

        old_x, old_y = track["centroid"]

        new_x, new_y = centroid

        vx = (new_x - old_x) / elapsed

        vy = (new_y - old_y) / elapsed

        old_vx, old_vy = track["velocity"]

        track["velocity"] = (

            0.5 * old_vx + 0.5 * vx,

            0.5 * old_vy + 0.5 * vy
        )

        track["centroid"] = centroid

        track["bbox"] = face_box

        track["last_seen"] = now

    # ==========================================
    # UPDATE FACE TRACKING
    # ==========================================

    def update(self, faces, timestamp=None):

        now = (

            time.monotonic()

            if timestamp is None

            else float(timestamp)
        )

        # Validate timestamp

        if not math.isfinite(now):

            raise ValueError(
                "Invalid tracking timestamp"
            )

        if (

            self.previous_timestamp is not None

            and now < self.previous_timestamp
        ):

            raise ValueError(
                "Tracking timestamps must be ordered"
            )

        self.previous_timestamp = now

        wall_time = datetime.now().isoformat(
            timespec="milliseconds"
        )

        # ======================================
        # VALIDATE FACE BOUNDING BOXES
        # ======================================

        valid_faces = []

        for face in faces:

            try:

                x, y, w, h = map(int, face)

                # Reject negative or zero dimensions

                if w <= 0 or h <= 0:

                    continue

                valid_faces.append(
                    (x, y, w, h)
                )

            except (
                TypeError,
                ValueError,
                OverflowError
            ):

                continue

        faces = valid_faces

        # ======================================
        # REMOVE EXPIRED TRACKS
        # ======================================

        for track_id in list(self.tracks):

            track = self.tracks[track_id]

            if (

                now - track["last_seen"]

                > TRACKING_MAX_MISSING_SECONDS
            ):

                del self.tracks[track_id]

        # Return empty list if no valid faces

        if not faces:

            return []

        centroids = [

            self.get_centroid(face)

            for face in faces
        ]

        assignments = {}

        track_ids = list(self.tracks)

        # ======================================
        # HUNGARIAN ALGORITHM MATCHING
        # ======================================

        if track_ids:

            invalid_cost = 1e6

            max_distance = float(
                TRACKING_MAX_DISTANCE
            )

            if not math.isfinite(max_distance) or max_distance <= 0:

                raise ValueError(
                    "Invalid tracking distance"
                )

            cost_matrix = np.full(

                (
                    len(track_ids),
                    len(faces)
                ),

                invalid_cost,

                dtype=np.float64
            )

            for row, track_id in enumerate(
                track_ids
            ):

                track = self.tracks[track_id]

                elapsed = min(

                    max(
                        now - track["last_seen"],
                        0.0
                    ),

                    0.25
                )

                cx, cy = track["centroid"]

                vx, vy = track["velocity"]

                predicted = (

                    cx + vx * elapsed,

                    cy + vy * elapsed
                )

                for column, centroid in enumerate(
                    centroids
                ):

                    distance = math.dist(
                        predicted,
                        centroid
                    )

                    if distance > max_distance:

                        continue

                    overlap = self.calculate_iou(

                        track["bbox"],

                        faces[column]
                    )

                    cost = (

                        0.7 * (
                            distance / max_distance
                        )

                        + 0.3 * (1.0 - overlap)
                    )

                    cost_matrix[
                        row,
                        column
                    ] = cost

            rows, columns = linear_sum_assignment(
                cost_matrix
            )

            for row, column in zip(
                rows,
                columns
            ):

                if (

                    cost_matrix[row, column]

                    >= invalid_cost
                ):

                    continue

                track_id = track_ids[row]

                self.update_track(

                    track_id,

                    faces[column],

                    centroids[column],

                    now
                )

                assignments[column] = track_id

        # ======================================
        # REGISTER UNMATCHED FACES
        # ======================================

        for index, face_box in enumerate(faces):

            if index not in assignments:

                assignments[index] = self.register(

                    face_box,

                    now
                )

        # ======================================
        # GENERATE TRACKING RESULTS
        # ======================================

        results = []

        for index, face_box in enumerate(faces):

            results.append({

                "track_id": assignments[index],

                "bbox": face_box,

                "centroid": centroids[index],

                "timestamp": wall_time,

                "observed_at": now
            })

        return results