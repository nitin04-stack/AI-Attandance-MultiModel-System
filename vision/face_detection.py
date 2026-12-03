import cv2
import mediapipe as mp
import numpy as np

from pathlib import Path


class FaceDetector:

    def __init__(self):

        model_path = (
            Path(__file__).resolve().parent.parent
            / "models"
            / "blaze_face_short_range.tflite"
        )

        if not model_path.exists():

            raise FileNotFoundError(
                f"Face detection model not found: {model_path}"
            )

        options = mp.tasks.vision.FaceDetectorOptions(

            base_options=mp.tasks.BaseOptions(

                model_asset_path=str(model_path)
            ),

            running_mode=(
                mp.tasks.vision.RunningMode.IMAGE
            ),

            min_detection_confidence=0.5,

            min_suppression_threshold=0.3
        )

        self.detector = (
            mp.tasks.vision.FaceDetector
            .create_from_options(options)
        )

        print("Face Detector initialized")
        print("Model: MediaPipe BlazeFace")


    def detect_faces(self, frame):

        if frame is None or frame.size == 0:

            return []

        height, width = frame.shape[:2]

        # Convert OpenCV BGR to RGB

        rgb_frame = cv2.cvtColor(

            frame,

            cv2.COLOR_BGR2RGB
        )

        image = mp.Image(

            image_format=mp.ImageFormat.SRGB,

            data=np.ascontiguousarray(rgb_frame)
        )

        result = self.detector.detect(image)

        faces = []

        for detection in result.detections:

            bbox = detection.bounding_box

            x1 = max(0, int(bbox.origin_x))

            y1 = max(0, int(bbox.origin_y))

            x2 = min(

                width,

                int(bbox.origin_x + bbox.width)
            )

            y2 = min(

                height,

                int(bbox.origin_y + bbox.height)
            )

            w = x2 - x1

            h = y2 - y1

            # Reject invalid or very small boxes

            if w < 30 or h < 30:

                continue

            faces.append((x1, y1, w, h))

        return faces


    def close(self):

        if self.detector is not None:

            self.detector.close()

            self.detector = None