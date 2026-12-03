import cv2
import time

from pathlib import Path

from vision.video_capture import VideoCapture
from vision.face_detection import FaceDetector

from database.db_manager import (
    initialize_database,
    get_all_students
)


BASE_DIR = Path(__file__).resolve().parent

DATASET_PATH = BASE_DIR / "student_db"


def capture_faces():

    initialize_database()

    students = get_all_students()

    if not students:
        print("Register a student first")
        return

    print("\nRegistered Students:")

    for student in students:
        print(f"{student[0]} - {student[1]}")

    try:
        student_id = int(input("Enter student ID: "))
    except ValueError:
        print("Invalid student ID")
        return

    valid_ids = [
        student[0] for student in students
    ]

    if student_id not in valid_ids:
        print("Student not found")
        return

    consent = input(
        "Student consent for face registration (yes/no): "
    ).strip().lower()

    if consent != "yes":
        print("Registration cancelled")
        return

    student_folder = (
        DATASET_PATH / str(student_id)
    )

    student_folder.mkdir(
        parents=True,
        exist_ok=True
    )

    if list(student_folder.glob("*.jpg")):
        print("Student face samples already exist")
        return

    detector = FaceDetector()
    camera = VideoCapture(source=0)

    count = 0
    total_samples = 5
    last_capture = 0

    print("Face enrollment started")
    print("Look towards the camera")
    print("Press Q to cancel")

    try:

        while count < total_samples:

            frame = camera.read_frame()

            if frame is None:
                break

            faces = detector.detect_faces(frame)

            if len(faces) == 1:

                x, y, w, h = faces[0]

                current_time = time.monotonic()

                if (
                    current_time - last_capture
                    >= 2
                ):

                    image_path = (
                        student_folder /
                        f"face_{count + 1}.jpg"
                    )

                    # Save original colour image
                    saved = cv2.imwrite(
                        str(image_path),
                        frame
                    )

                    if saved:

                        count += 1
                        last_capture = current_time

                        print(
                            f"Captured: {count}/{total_samples}"
                        )

                cv2.rectangle(
                    frame,
                    (x, y),
                    (x+w, y+h),
                    (0, 255, 0),
                    2
                )

            cv2.rectangle(
                frame,
                (5, 5),
                (300, 55),
                (0, 0, 0),
                -1
            )

            cv2.putText(
                frame,
                f"Captured: {count}/{total_samples}",
                (15, 38),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.8,
                (0, 255, 255),
                2
            )

            cv2.imshow(
                "DeepFace Enrollment",
                frame
            )

            if cv2.waitKey(1) & 0xFF == ord("q"):
                break

    finally:

        camera.release()

        if count < total_samples:

            for image in student_folder.glob("*.jpg"):
                image.unlink()

            print("Incomplete enrollment discarded")

        else:

            print("Face enrollment completed")


if __name__ == "__main__":
    capture_faces()