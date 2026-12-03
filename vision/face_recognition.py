import math
import time

import cv2
import numpy as np

from pathlib import Path
from deepface import DeepFace

from database.db_manager import get_all_students


class FaceRecognizer:

    def __init__(self):

        self.db_path = (
            Path(__file__).resolve().parent.parent
            / "student_db"
        )

        self.db_path.mkdir(
            parents=True,
            exist_ok=True
        )

        self.students = {}

        self.model_name = "VGG-Face"

        self.warmed_up = False

        # Experimental recognition safeguards
        # These require validation on real samples.

        self.max_distance = 0.60

        self.min_identity_margin = 0.05

        self.load_students()

        self.warm_up()

    # ==========================================
    # LOAD REGISTERED STUDENTS
    # ==========================================

    def load_students(self):

        self.students = {}

        for student in get_all_students():

            student_id = int(student[0])

            folder = (
                self.db_path / str(student_id)
            )

            # Only students with active face samples
            # are eligible for biometric recognition.

            if not folder.is_dir():

                continue

            samples = list(
                folder.glob("*.jpg")
            )

            if len(samples) < 5:

                continue

            self.students[student_id] = {

                "name": student[1],

                "roll_no": student[2],

                "department": student[3]
            }

        print(
            "Active enrolled students:",
            len(self.students)
        )

        print(
            "Active student IDs:",
            sorted(self.students)
        )

    # ==========================================
    # INITIALIZE RECOGNITION MODEL
    # ==========================================

    def warm_up(self):

        if self.warmed_up:

            return

        print(
            "\nInitializing recognition model..."
        )

        start = time.monotonic()

        DeepFace.build_model(
            self.model_name
        )

        sample = None

        for student_id in self.students:

            folder = (
                self.db_path
                / str(student_id)
            )

            for image_path in sorted(
                folder.glob("*.jpg")
            ):

                image = cv2.imread(
                    str(image_path)
                )

                if image is not None:

                    sample = image

                    break

            if sample is not None:

                break

        if sample is not None:

            DeepFace.find(

                img_path=sample,

                db_path=str(self.db_path),

                model_name=self.model_name,

                detector_backend="skip",

                distance_metric="cosine",

                enforce_detection=False,

                silent=True
            )

        else:

            dummy = np.full(

                (224, 224, 3),

                127,

                dtype=np.uint8
            )

            DeepFace.represent(

                img_path=dummy,

                model_name=self.model_name,

                detector_backend="skip",

                enforce_detection=False
            )

        self.warmed_up = True

        print(
            "Face recognition model ready"
        )

        print(
            "Warm-up completed in",
            round(time.monotonic() - start, 2),
            "seconds"
        )

    # ==========================================
    # UNKNOWN FACE RESULT
    # ==========================================

    def unknown_result(
        self,
        reason="No reliable match"
    ):

        return {

            "student_id": None,

            "name": "Unknown",

            "roll_no": None,

            "distance": None,

            "recognized": False,

            "reason": reason
        }

    # ==========================================
    # VALIDATE AND CROP FACE
    # ==========================================

    def crop_face(self, frame, face_box):

        if frame is None:

            return None

        if not isinstance(frame, np.ndarray):

            return None

        if frame.ndim != 3:

            return None

        if frame.shape[2] != 3:

            return None

        try:

            x, y, w, h = map(
                int, face_box
            )

        except (
            ValueError,
            TypeError,
            OverflowError
        ):

            return None

        if w <= 0 or h <= 0:

            return None

        height, width = frame.shape[:2]

        x1 = max(0, x)

        y1 = max(0, y)

        x2 = min(width, x + w)

        y2 = min(height, y + h)

        if x2 <= x1 or y2 <= y1:

            return None

        face = frame[y1:y2, x1:x2]

        if face.size == 0:

            return None

        if min(face.shape[:2]) < 60:

            return None

        return np.ascontiguousarray(face)

    # ==========================================
    # COLLECT BEST MATCH PER STUDENT
    # ==========================================

    def get_identity_matches(self, matches):

        identity_scores = {}

        for _, row in matches.iterrows():

            try:

                image_path = Path(
                    row["identity"]
                ).resolve()

                student_id = int(
                    image_path.parent.name
                )

                distance = float(
                    row["distance"]
                )

                threshold = float(
                    row["threshold"]
                ) if "threshold" in row else (
                    self.max_distance
                )

            except (
                ValueError,
                TypeError,
                KeyError,
                OverflowError
            ):

                continue

            if student_id not in self.students:

                continue

            expected_folder = (

                self.db_path
                / str(student_id)

            ).resolve()

            if image_path.parent != expected_folder:

                continue

            if not image_path.is_file():

                continue

            if not math.isfinite(distance):

                continue

            if not math.isfinite(threshold):

                continue

            if distance < 0 or distance > 2:

                continue

            if threshold <= 0:

                continue

            previous = identity_scores.get(
                student_id
            )

            if (
                previous is None
                or distance < previous["distance"]
            ):

                identity_scores[student_id] = {

                    "student_id": student_id,

                    "distance": distance,

                    "threshold": min(
                        threshold,
                        self.max_distance
                    )
                }

        return sorted(

            identity_scores.values(),

            key=lambda item: item["distance"]
        )

    # ==========================================
    # FACE RECOGNITION
    # ==========================================

    def recognize_face(self, frame, face_box):

        face = self.crop_face(
            frame,
            face_box
        )

        if face is None:

            return self.unknown_result(
                "Invalid or small face crop"
            )

        if not self.students:

            return self.unknown_result(
                "No active enrolled students"
            )

        try:

            results = DeepFace.find(

                img_path=face,

                db_path=str(self.db_path),

                model_name=self.model_name,

                detector_backend="skip",

                distance_metric="cosine",

                enforce_detection=False,

                silent=True
            )

            if not results:

                return self.unknown_result(
                    "No recognition result"
                )

            matches = results[0]

            if matches.empty:

                return self.unknown_result(
                    "No matching face"
                )

            identities = (
                self.get_identity_matches(
                    matches
                )
            )

            if not identities:

                return self.unknown_result(
                    "No valid identity matches"
                )

            best = identities[0]

            student_id = best["student_id"]

            distance = best["distance"]

            if distance > best["threshold"]:

                print(
                    "[REJECTED] Distance:",
                    round(distance, 4)
                )

                return self.unknown_result(
                    "Distance threshold exceeded"
                )

            # Compare different student identities,
            # not two images of the same student.

            margin = None

            if len(identities) > 1:

                second_best = identities[1]

                margin = (

                    second_best["distance"]
                    - distance
                )

                if margin < self.min_identity_margin:

                    print(

                        "[AMBIGUOUS]",

                        "Best ID:",
                        student_id,

                        "Second ID:",
                        second_best["student_id"],

                        "Margin:",
                        round(margin, 4)
                    )

                    return self.unknown_result(
                        "Ambiguous identity match"
                    )

            student = self.students[student_id]

            print(

                "[MATCH]",

                "Student ID:",
                student_id,

                "Distance:",
                round(distance, 4),

                "Margin:",
                round(margin, 4)
                if margin is not None
                else "Unavailable"
            )

            return {

                "student_id": student_id,

                "name": student["name"],

                "roll_no": student["roll_no"],

                "distance": distance,

                "identity_margin": margin,

                "recognized": True
            }

        except Exception as error:

            print(
                "Recognition error:",
                error
            )

            return self.unknown_result(
                "Recognition processing error"
            )