import math
import cv2
import mediapipe as mp
import numpy as np

from pathlib import Path


class HeadPoseEstimator:

    def __init__(self):

        self.landmarker = None

        model_path = (
            Path(__file__).resolve().parent.parent
            / "models"
            / "face_landmarker.task"
        )

        if not model_path.is_file():

            raise RuntimeError(
                f"Face landmarker model not found: "
                f"{model_path}"
            )

        options = mp.tasks.vision.FaceLandmarkerOptions(

            base_options=mp.tasks.BaseOptions(
                model_asset_path=str(model_path)
            ),

            running_mode=(
                mp.tasks.vision.RunningMode.IMAGE
            ),

            num_faces=1,

            min_face_detection_confidence=0.5,

            min_face_presence_confidence=0.5,

            output_facial_transformation_matrixes=True
        )

        self.landmarker = (

            mp.tasks.vision.FaceLandmarker
            .create_from_options(options)
        )

        print("Head Pose Estimator initialized")

    # ==========================================
    # ESTIMATE HEAD POSE
    # ==========================================

    def estimate(self, frame, face_box):

        if self.landmarker is None:

            return None

        if frame is None or frame.size == 0:

            return None

        try:

            x, y, w, h = map(int, face_box)

        except (
            ValueError,
            TypeError,
            OverflowError
        ):

            return None

        if w <= 0 or h <= 0:

            return None

        # Add padding around detected face

        padding = int(w * 0.25)

        height, width = frame.shape[:2]

        x1 = max(0, x - padding)

        y1 = max(0, y - padding)

        x2 = min(width, x + w + padding)

        y2 = min(height, y + h + padding)

        if x2 <= x1 or y2 <= y1:

            return None

        face = frame[y1:y2, x1:x2]

        if face.size == 0:

            return None

        # Convert BGR to RGB

        rgb_face = cv2.cvtColor(
            face,
            cv2.COLOR_BGR2RGB
        )

        image = mp.Image(

            image_format=mp.ImageFormat.SRGB,

            data=np.ascontiguousarray(rgb_face)
        )

        # Detect facial landmarks

        result = self.landmarker.detect(image)

        if not result.face_landmarks:

            return None

        if not result.facial_transformation_matrixes:

            return None

        matrix = np.asarray(

            result.facial_transformation_matrixes[0],

            dtype=np.float64
        )

        if matrix.shape != (4, 4):

            return None

        if not np.isfinite(matrix).all():

            return None

        rotation = matrix[:3, :3]

        # Normalize rotation matrix

        try:

            u, _, vt = np.linalg.svd(rotation)

            rotation = u @ vt

            if np.linalg.det(rotation) < 0:

                u[:, -1] *= -1

                rotation = u @ vt

            angles = cv2.RQDecomp3x3(
                rotation
            )[0]

        except (
            np.linalg.LinAlgError,
            cv2.error
        ):

            return None

        pitch = float(angles[0])

        yaw = float(angles[1])

        roll = float(angles[2])

        if not all(

            math.isfinite(angle)

            for angle in (pitch, yaw, roll)
        ):

            return None

        # Estimate nose position in full frame

        landmarks = result.face_landmarks[0]

        if len(landmarks) <= 1:

            return None

        nose = landmarks[1]

        nose_x = x1 + nose.x * (x2 - x1)

        nose_y = y1 + nose.y * (y2 - y1)

        if not (
            math.isfinite(nose_x)
            and math.isfinite(nose_y)
        ):

            return None

        # Classify observable head direction

        if abs(yaw) > 25:

            direction = "Side-facing"

        elif abs(pitch) > 20:

            direction = "Tilted vertically"

        else:

            direction = "Forward-facing"

        return {

            "pitch": pitch,

            "yaw": yaw,

            "roll": roll,

            "direction": direction,

            "nose_x": float(nose_x),

            "nose_y": float(nose_y),

            "face_width": float(w)
        }

    # ==========================================
    # RELEASE RESOURCES
    # ==========================================

    def close(self):

        if self.landmarker is not None:

            self.landmarker.close()

            self.landmarker = None

            print("Head Pose Estimator closed")