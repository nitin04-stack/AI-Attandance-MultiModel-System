import cv2
import time
import math

from pathlib import Path
from collections import Counter

from config import (
    RECOGNITION_INTERVAL,
    RECOGNITION_CACHE_SECONDS,
    ENGAGEMENT_SAMPLE_INTERVAL,
    FUSION_BUFFER_SECONDS,
    AUDIO_ENABLED
)

from vision.face_detection import FaceDetector
from vision.face_recognition import FaceRecognizer
from vision.face_tracking import FaceTracker
from vision.head_pose import HeadPoseEstimator

from audio.audio_extraction import AudioExtractor
from audio.audio_preprocessing import AudioPreprocessor

from session_controller import SessionController

from main import draw_statistics, draw_face


VIDEO_PATH = Path(__file__).parent / "classroom.mp4"


def main():

    cap = None
    controller = None
    pose_estimator = None

    session_time = 0.0

    try:

        if not VIDEO_PATH.exists():

            raise FileNotFoundError(
                "classroom.mp4 not found"
            )

        print("Starting Multimodel Attandance System")

        print("Mode: Recorded Video")

        cap = cv2.VideoCapture(str(VIDEO_PATH))

        if not cap.isOpened():

            raise RuntimeError(
                "Unable to open video"
            )

        fps = cap.get(cv2.CAP_PROP_FPS)

        if not math.isfinite(fps) or fps <= 0:

            raise RuntimeError("Invalid video FPS")

        detector = FaceDetector()

        recognizer = FaceRecognizer()

        tracker = FaceTracker()

        pose_estimator = HeadPoseEstimator()

        controller = SessionController(
            session_start=time.monotonic()
        )

        audio_segments = []

        audio_index = 0

        # Extract recorded audio

        if AUDIO_ENABLED:

            try:

                extractor = AudioExtractor()

                preprocessor = AudioPreprocessor()

                audio, sr = extractor.extract_from_video(
                    str(VIDEO_PATH)
                )

                audio_segments = (
                    preprocessor.segment_audio(audio, sr)
                )

                print("Audio extracted successfully")

                print(
                    "Audio segments:",
                    len(audio_segments)
                )

            except Exception as error:

                print("Audio unavailable:", error)

        recognition_cache = {}

        last_recognition = {}

        previous_tracks = set()

        last_visual_sample = -1.0

        frame_number = 0

        print("Video processing started")

        print("Press Q to stop")

        cv2.namedWindow(
            "Multimodel Attandance System",
            cv2.WINDOW_NORMAL
        )

        cv2.resizeWindow(
            "Multimodel Attandance System",
            1000, 650
        )

        while True:

            success, frame = cap.read()

            if not success:

                print("Video processing completed")

                break

            session_time = frame_number / fps

            frame_number += 1

            # Face detection and tracking

            faces = detector.detect_faces(frame)

            tracks = tracker.update(
                faces,
                timestamp=session_time
            )

            active_tracks = {
                item["track_id"]
                for item in tracks
            }

            for track_id in previous_tracks - active_tracks:

                recognition_cache.pop(track_id, None)

                last_recognition.pop(track_id, None)

            previous_tracks = active_tracks

            # Face recognition

            for item in tracks:

                track_id = item["track_id"]

                previous_time = last_recognition.get(
                    track_id, -1000
                )

                if (
                    session_time - previous_time
                    >= RECOGNITION_INTERVAL
                ):

                    result = recognizer.recognize_face(
                        frame,
                        item["bbox"]
                    )

                    recognition_cache[track_id] = (
                        result, session_time
                    )

                    last_recognition[track_id] = (
                        session_time
                    )

            observations = []

            recognized = {}

            for item in tracks:

                track_id = item["track_id"]

                cached = recognition_cache.get(track_id)

                if cached is None:

                    continue

                result, recognized_at = cached

                if (
                    session_time - recognized_at
                    > RECOGNITION_CACHE_SECONDS
                ):

                    continue

                if result and result.get("recognized"):

                    recognized[track_id] = result

                    observations.append({

                        "student_id": result["student_id"],

                        "track_id": track_id

                    })

            # Reject duplicate identity matches

            counts = Counter(
                item["student_id"]
                for item in observations
            )

            observations = [

                item for item in observations

                if counts[item["student_id"]] == 1

            ]

            visible = controller.update_attendance(
                observations,
                session_time
            )

            # Visual activity analysis

            if (
                last_visual_sample < 0

                or session_time - last_visual_sample
                >= ENGAGEMENT_SAMPLE_INTERVAL
            ):

                visual_observations = []

                for item in tracks:

                    result = recognized.get(
                        item["track_id"]
                    )

                    if result is None:

                        continue

                    student_id = result["student_id"]

                    if student_id not in visible:

                        continue

                    pose = pose_estimator.estimate(
                        frame,
                        item["bbox"]
                    )

                    visual_observations.append(
                        (student_id, pose)
                    )

                controller.update_visual(
                    visual_observations,
                    session_time
                )

                last_visual_sample = session_time

            # Process synchronized audio

            while audio_index < len(audio_segments):

                segment = audio_segments[audio_index]

                if segment["end_time"] > session_time:

                    break

                controller.update_audio(segment)

                audio_index += 1

            # Process completed windows

            controller.process_ready_windows(

                max(
                    0.0,
                    session_time - FUSION_BUFFER_SECONDS
                )

            )

            # Draw face labels

            for item in tracks:

                result = recognized.get(
                    item["track_id"]
                )

                label = "Unverified"

                color = (0, 255, 255)

                if result is not None:

                    student = visible.get(
                        result["student_id"]
                    )

                    if student is not None:

                        if student["marked"]:

                            status = "Present"

                            color = (0, 255, 0)

                        else:

                            status = "Pending"

                        label = (
                            f'{result["name"]} | {status}'
                        )

                draw_face(
                    frame,
                    item["bbox"],
                    label,
                    color
                )

            # Statistics panel

            lines = [

                ("Mode: Recorded Video", (255, 255, 255)),

                (f"Faces: {len(faces)}", (255, 255, 255)),

                (
                    f"Present: {controller.attendance.get_present_count()}",
                    (0, 255, 0)
                ),

                (
                    f"Video time: {session_time:.1f}s",
                    (255, 255, 255)
                )

            ]

            context = controller.current_context

            if context is not None:

                score = context.get(
                    "scoring", {}
                ).get("activity_score")

                speech = context.get("speech_ratio")

                noise = context.get("noise_ratio")

                if score is not None:

                    lines.append((
                        f"Activity: {score:.2f}/100",
                        (0, 255, 255)
                    ))

                if speech is not None:

                    lines.append((
                        f"Speech: {speech:.1f}%",
                        (255, 255, 0)
                    ))

                if noise is not None:

                    lines.append((
                        f"Noise: {noise:.1f}%",
                        (0, 165, 255)
                    ))

                lines.append((
                    f'Fusion: {context["mode"]}',
                    (0, 215, 255)
                ))

            else:

                lines.append((
                    "Fusion: Collecting data",
                    (0, 215, 255)
                ))

            draw_statistics(frame, lines)

            cv2.imshow(
                "Multimodel Attandance System",
                frame
            )

            if cv2.waitKey(1) & 0xFF == ord("q"):

                break

    finally:

        if cap is not None:

            cap.release()

        try:

            if controller is not None:

                while audio_index < len(audio_segments):

                    segment = audio_segments[audio_index]

                    if segment["end_time"] > session_time:

                        break

                    controller.update_audio(segment)

                    audio_index += 1

                controller.finish(session_time)

        finally:

            if pose_estimator is not None:

                pose_estimator.close()

            cv2.destroyAllWindows()

            print("Application closed")


if __name__ == "__main__":

    main()