import cv2
import time
import traceback
import os
from vision.identity_verification import IdentityVerifier
from pathlib import Path
from collections import Counter
from concurrent.futures import ThreadPoolExecutor

from backend.frame_stream import frame_publisher

from config import (
    CAMERA_SOURCE,
    AUDIO_ENABLED,
    RECOGNITION_INTERVAL,
    RECOGNITION_CACHE_SECONDS,
    ENGAGEMENT_SAMPLE_INTERVAL,
    FUSION_BUFFER_SECONDS
)

from vision.video_capture import VideoCapture
from vision.face_detection import FaceDetector
from vision.face_recognition import FaceRecognizer
from vision.face_tracking import FaceTracker
from vision.head_pose import HeadPoseEstimator

from audio.audio_capture import AudioCapture

from session_controller import SessionController

from database.academic_session_manager import (
    get_session_student_ids,
    link_engine_session
)


# ==========================================
# SESSION ENVIRONMENT VARIABLES
# ==========================================

STOP_FILE = os.environ.get("ATTENDANCE_STOP_FILE")

ACADEMIC_SESSION_ID = os.environ.get(
    "ACADEMIC_SESSION_ID"
)

COMPLETE_FILE = os.environ.get(
    "ATTENDANCE_COMPLETE_FILE"
)


# ==========================================
# STOP SESSION CHECK
# ==========================================

def stop_requested():

    if not STOP_FILE:
        return False

    return Path(STOP_FILE).exists()


# ==========================================
# STATISTICS PANEL
# ==========================================

def draw_statistics(frame, lines):

    overlay = frame.copy()

    font = cv2.FONT_HERSHEY_SIMPLEX

    widths = [
        cv2.getTextSize(
            text,
            font,
            0.55,
            2
        )[0][0]

        for text, color in lines
    ]

    width = max(widths, default=0) + 30

    height = len(lines) * 27 + 20

    cv2.rectangle(
        overlay,
        (5, 5),
        (
            min(width, frame.shape[1] - 5),
            min(height, frame.shape[0] - 5)
        ),
        (0, 0, 0),
        -1
    )

    cv2.addWeighted(
        overlay,
        0.85,
        frame,
        0.15,
        0,
        frame
    )

    for index, (text, color) in enumerate(lines):

        cv2.putText(
            frame,
            text,
            (15, 28 + index * 27),
            font,
            0.55,
            color,
            2,
            cv2.LINE_AA
        )


# ==========================================
# FACE BOUNDING BOX AND LABEL
# ==========================================

def draw_face(frame, bbox, label, color):

    x, y, w, h = bbox

    cv2.rectangle(
        frame,
        (x, y),
        (x + w, y + h),
        color,
        2
    )

    size = cv2.getTextSize(
        label,
        cv2.FONT_HERSHEY_SIMPLEX,
        0.5,
        2
    )[0]

    label_y = max(25, y - 8)

    cv2.rectangle(
        frame,
        (x, label_y - 20),
        (x + size[0] + 10, label_y + 5),
        (0, 0, 0),
        -1
    )

    cv2.putText(
        frame,
        label,
        (x + 5, label_y),
        cv2.FONT_HERSHEY_SIMPLEX,
        0.5,
        color,
        2
    )


# ==========================================
# MAIN APPLICATION
# ==========================================

def main():

    camera = None
    detector = None

    microphone = None

    pose_estimator = None

    controller = None

    executor = None

    pending = None

    recognition_cache = {}

    last_recognition = {}

    previous_tracks = set()

    session_time = 0.0

    last_visual_sample = -1.0

    failed = False


    try:

        print(
            "\nStarting Multimodel Attandance System..."
        )


        # ==================================
        # VALIDATE CAMERA SOURCE
        # ==================================

        if not isinstance(CAMERA_SOURCE, int):

            raise ValueError(
                "Use CAMERA_SOURCE = 0 for this live test"
            )


        # ==================================
        # LOAD ACADEMIC SESSION STUDENTS
        # ==================================

        allowed_student_ids = None

        if ACADEMIC_SESSION_ID:

            allowed_student_ids = (
                get_session_student_ids(
                    ACADEMIC_SESSION_ID
                )
            )

            if not allowed_student_ids:

                raise ValueError(
                    "No assigned students found "
                    "for academic session"
                )

            print(
                f"Academic session loaded: "
                f"{len(allowed_student_ids)} "
                f"assigned students"
            )

        elif STOP_FILE:

            raise RuntimeError(
                "Dashboard session requires "
                "an academic session ID"
            )


        # ==================================
        # INITIALIZE VISION MODULES
        # ==================================

        camera = VideoCapture(
            source=CAMERA_SOURCE
        )

        detector = FaceDetector()

        tracker = FaceTracker()

        identity_verifier = IdentityVerifier(
            required_matches=2
        )

        recognizer = FaceRecognizer()
        recognizer.warm_up()

        pose_estimator = HeadPoseEstimator()

        print("Vision modules initialized")


        # ==================================
        # INITIALIZE SESSION CONTROLLER
        # ==================================

        controller = SessionController(
            session_start=time.monotonic(),
            expected_student_count=(
                len(allowed_student_ids)
                if allowed_student_ids is not None
                else None
            )
        )


        # ==================================
        # LINK ACADEMIC AND AI ENGINE SESSION
        # ==================================

        if ACADEMIC_SESSION_ID:

            engine_session_id = getattr(

                controller,

                "session_id",

                None
            )

            if not engine_session_id:

                engine_session_id = getattr(

                    controller.attendance,

                    "session_id",

                    None
                )

            if not engine_session_id:

                raise RuntimeError(
                    "AI engine session ID not found"
                )

            link_engine_session(

                ACADEMIC_SESSION_ID,

                str(engine_session_id)
            )

            print(
                "Academic session linked:",
                ACADEMIC_SESSION_ID
            )

            print(
                "Engine session ID:",
                engine_session_id
            )


        # ==================================
        # RECOGNITION THREAD
        # ==================================

        executor = ThreadPoolExecutor(
            max_workers=1
        )

        session_start = time.monotonic()

        controller.synchronizer.session_start = (
            session_start
        )


        # ==================================
        # INITIALIZE AUDIO MODULE
        # ==================================

        if AUDIO_ENABLED:

            try:

                microphone = AudioCapture()

                microphone.start(
                    session_start=session_start
                )

                print("Microphone started")

            except Exception as error:

                print(
                    "Audio unavailable:",
                    error
                )

                if microphone is not None:

                    try:

                        microphone.stop()

                    except Exception:

                        pass

                microphone = None


        print(
            "Multimodel Attandance System "
            "started successfully"
        )


        # ==================================
        # DASHBOARD / STANDALONE MODE
        # ==================================

        if STOP_FILE is None:

            print("Press Q to end the session")

            cv2.namedWindow(

                "Multimodel Attandance System",

                cv2.WINDOW_NORMAL
            )

            cv2.resizeWindow(

                "Multimodel Attandance System",

                1000,

                650
            )

        else:

            print(
                "Dashboard mode: "
                "use Stop Session to exit"
            )


        first_frame = True


        # ==================================
        # MAIN CAMERA PROCESSING LOOP
        # ==================================

        while True:


            # CHECK STOP REQUEST

            if stop_requested():

                print(
                    "Dashboard requested session stop"
                )

                break


            # READ CAMERA FRAME

            frame = camera.read_frame()

            if frame is None:

                print(
                    "No camera frame received"
                )

                failed = True

                break


            session_time = (

                time.monotonic()

                - session_start
            )


            # ==================================
            # FACE DETECTION
            # ==================================

            faces = detector.detect_faces(
                frame
            )


            # ==================================
            # FACE TRACKING
            # ==================================

            tracked_faces = tracker.update(

                faces,

                timestamp=session_time
            )

            active_tracks = {

                item["track_id"]

                for item in tracked_faces
            }


            # ==================================
            # REMOVE STALE IDENTITIES
            # ==================================

            for track_id in (
                previous_tracks - active_tracks
            ):

                recognition_cache.pop(
                    track_id,
                    None
                )

                last_recognition.pop(
                    track_id,
                    None
                )

                if (

                    pending is not None

                    and pending["track_id"]
                        == track_id
                ):

                    pending["invalid"] = True


            identity_verifier.update_active_tracks(
                active_tracks
            )


            # ==================================
            # RECEIVE DEEPFACE RESULT
            # ==================================

            if pending is not None:

                if pending["future"].done():

                    try:

                        result = (
                            pending["future"].result()
                        )

                        track_id = pending["track_id"]

                        age = (

                            session_time

                            - pending["timestamp"]
                        )

                        if (

                            not pending["invalid"]

                            and track_id
                                in active_tracks

                            and age <=
                                RECOGNITION_CACHE_SECONDS
                        ):

                            verified_result = identity_verifier.verify(

                                track_id=track_id,

                                result=result,

                                allowed_student_ids=allowed_student_ids
                            )

                            if verified_result is not None:

                                recognition_cache[track_id] = (

                                    verified_result,

                                    pending["timestamp"]
                                )

                            else:

                                recognition_cache.pop(
                                    track_id,
                                    None
                                )
                    except Exception as error:

                        print(
                            "Recognition error:",
                            error
                        )

                    pending = None


            # ==================================
            # SCHEDULE FACE RECOGNITION
            # ==================================

            eligible = [

                item

                for item in tracked_faces

                if session_time -
                    last_recognition.get(

                        item["track_id"],

                        -1000

                    ) >= RECOGNITION_INTERVAL
            ]


            if eligible and pending is None:

                item = min(

                    eligible,

                    key=lambda face:

                        last_recognition.get(

                            face["track_id"],

                            -1000
                        )
                )

                track_id = item["track_id"]

                last_recognition[track_id] = (
                    session_time
                )

                future = executor.submit(

                    recognizer.recognize_face,

                    frame.copy(),

                    item["bbox"]
                )

                pending = {

                    "future": future,

                    "track_id": track_id,

                    "timestamp": session_time,

                    "invalid": False
                }


            # ==================================
            # PREPARE ATTENDANCE OBSERVATIONS
            # ==================================

            observations = []

            recognized = {}


            for item in tracked_faces:

                track_id = item["track_id"]

                cached = recognition_cache.get(
                    track_id
                )

                if cached is None:

                    continue


                result, recognized_at = cached


                if (

                    session_time - recognized_at

                    > RECOGNITION_CACHE_SECONDS
                ):

                    continue


                if result and result.get(
                    "recognized"
                ):


                    # ==========================
                    # CLASSROOM STUDENT FILTER
                    # ==========================

                    if (

                        allowed_student_ids
                            is not None

                        and int(result["student_id"])
                            not in allowed_student_ids
                    ):

                        continue


                    recognized[track_id] = result


                    observations.append({

                        "student_id":
                            result["student_id"],

                        "track_id":
                            track_id
                    })


            # ==================================
            # REJECT DUPLICATE IDENTITIES
            # ==================================

            identity_counts = Counter(

                item["student_id"]

                for item in observations
            )


            observations = [

                item

                for item in observations

                if identity_counts[
                    item["student_id"]
                ] == 1
            ]


            # ==================================
            # UPDATE ATTENDANCE
            # ==================================

            visible_students = (

                controller.update_attendance(

                    observations,

                    session_time
                )
            )


            # ==================================
            # VISUAL ACTIVITY ANALYSIS
            # ==================================

            if (

                last_visual_sample < 0

                or session_time - last_visual_sample

                >= ENGAGEMENT_SAMPLE_INTERVAL
            ):

                visual_observations = []


                for item in tracked_faces:

                    result = recognized.get(
                        item["track_id"]
                    )

                    if result is None:

                        continue


                    student_id = result[
                        "student_id"
                    ]


                    if student_id not in visible_students:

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


            # ==================================
            # AUDIO ANALYSIS
            # ==================================

            if microphone is not None:

                for _ in range(10):

                    segment = (
                        microphone.read_segment()
                    )

                    if segment is None:

                        break


                    controller.update_audio(
                        segment
                    )


            # ==================================
            # MULTIMODAL SYNCHRONIZATION
            # ==================================

            controller.process_ready_windows(

                max(

                    0.0,

                    session_time

                    - FUSION_BUFFER_SECONDS
                )
            )


            # ==================================
            # DRAW FACE BOUNDING BOXES
            # ==================================

            for item in tracked_faces:

                track_id = item["track_id"]

                result = recognized.get(
                    track_id
                )


                label = (
                    f"ID {track_id} | Unverified"
                )

                color = (0, 255, 255)


                if result is not None:

                    student_id = result["student_id"]

                    student = visible_students.get(
                        student_id
                    )


                    if student is not None:


                        if student["marked"]:

                            status = "Present"

                            color = (0, 255, 0)


                        else:

                            seconds = int(
                                student["duration"]
                            )

                            status = (
                                f"Pending {seconds}s"
                            )


                        label = (

                            f'{result["name"]}'

                            f' | {status}'
                        )


                    else:

                        label = "Identity conflict"

                        color = (0, 0, 255)


                draw_face(

                    frame,

                    item["bbox"],

                    label,

                    color
                )


            # ==================================
            # DASHBOARD STATISTICS
            # ==================================

            lines = [

                (

                    f"Faces: {len(faces)}",

                    (255, 255, 255)
                ),

                (

                    f"Tracked: {len(tracked_faces)}",

                    (255, 255, 255)
                ),

                (

                    "Present: "

                    f"{controller.attendance.get_present_count()}",

                    (0, 255, 0)
                ),

                (

                    f"Time: {session_time:.1f}s",

                    (255, 255, 255)
                ),

                (

                    "Audio: ON"

                    if microphone is not None

                    else "Audio: OFF",

                    (255, 255, 0)
                )
            ]


            # ==================================
            # MULTIMODAL CONTEXT
            # ==================================

            context = controller.current_context


            if context is not None:


                score = context.get(

                    "scoring",

                    {}

                ).get("activity_score")


                if score is not None:

                    lines.append((

                        f"Activity: {score:.1f}/100",

                        (0, 255, 255)
                    ))


                else:

                    lines.append((

                        "Activity: Insufficient data",

                        (0, 255, 255)
                    ))


                speech = context.get(
                    "speech_ratio"
                )

                noise = context.get(
                    "noise_ratio"
                )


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


            # ==================================
            # DRAW STATISTICS PANEL
            # ==================================

            draw_statistics(

                frame,

                lines
            )


            # ==================================
            # PUBLISH FRAME TO REACT DASHBOARD
            # ==================================

            frame_publisher.publish(frame)


            if first_frame:

                print(

                    "First processed camera frame ready",

                    flush=True
                )

                first_frame = False


            # ==================================
            # STANDALONE OPENCV WINDOW
            # ==================================

            if STOP_FILE is None:

                cv2.imshow(

                    "Multimodel Attandance System",

                    frame
                )


                if cv2.waitKey(1) & 0xFF == ord("q"):

                    break


    # ======================================
    # HANDLE MANUAL INTERRUPTION
    # ======================================

    except KeyboardInterrupt:

        if ACADEMIC_SESSION_ID:

            failed = True

        print("\nSession stopped")


    # ======================================
    # HANDLE UNEXPECTED ERRORS
    # ======================================

    except Exception:

        failed = True

        traceback.print_exc()


    # ======================================
    # RESOURCE CLEANUP
    # ======================================

    finally:


        def cleanup(action):

            nonlocal failed

            try:

                action()

            except Exception:

                failed = True

                traceback.print_exc()


        # CLOSE FRAME PUBLISHER

        cleanup(
            frame_publisher.close
        )


        # STOP MICROPHONE

        if microphone is not None:

            cleanup(
                microphone.stop
            )


            # PROCESS REMAINING AUDIO SEGMENTS

            if controller is not None:


                def drain_audio():

                    while True:

                        segment = (
                            microphone.read_segment()
                        )

                        if segment is None:

                            break


                        if segment["end_time"] <= session_time:

                            controller.update_audio(
                                segment
                            )


                cleanup(
                    drain_audio
                )


        # RELEASE CAMERA

        if camera is not None:

            cleanup(
                camera.release
            )


        # CLOSE RECOGNITION THREAD

        if executor is not None:

            cleanup(

                lambda: executor.shutdown(

                    wait=True,

                    cancel_futures=True
                )
            )


        # CLOSE FACE DETECTOR

        if detector is not None:

            cleanup(detector.close)

        # CLOSE MEDIAPIPE

        if pose_estimator is not None:

            cleanup(
                pose_estimator.close
            )


        # FINISH SESSION AND SAVE ATTENDANCE

        if controller is not None:

            cleanup(

                lambda: controller.finish(
                    session_time
                )
            )


        # CLOSE OPENCV WINDOWS

        if STOP_FILE is None:

            cleanup(cv2.destroyAllWindows)


        print(
            "\nMultimodel Attandance System closed"
        )


    # ======================================
    # CONFIRM SUCCESSFUL ACADEMIC SESSION
    # ======================================

    if (

        not failed

        and ACADEMIC_SESSION_ID

        and COMPLETE_FILE

        and stop_requested()

        and session_time > 0
    ):

        Path(COMPLETE_FILE).touch()


    # ======================================
    # RETURN FAILURE STATUS IF REQUIRED
    # ======================================

    if failed:

        raise SystemExit(1)


# ==========================================
# APPLICATION ENTRY POINT
# ==========================================

if __name__ == "__main__":

    main()