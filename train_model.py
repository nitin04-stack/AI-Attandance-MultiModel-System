import cv2
import numpy as np
from pathlib import Path

from database.db_manager import get_all_students


BASE_DIR = Path(__file__).resolve().parent

DATASET_PATH = BASE_DIR / "data" / "faces"

MODEL_PATH = BASE_DIR / "models" / "face_model.yml"


def train_model():

    if not DATASET_PATH.exists():
        print("Face dataset not found")
        return

    recognizer = cv2.face.LBPHFaceRecognizer_create()

    faces = []
    labels = []

    valid_ids = {
        student[0] for student in get_all_students()
    }

    for student_folder in DATASET_PATH.iterdir():

        if not student_folder.is_dir():
            continue

        if not student_folder.name.isdigit():
            continue

        student_id = int(student_folder.name)

        if student_id not in valid_ids:
            continue

        for image_path in student_folder.glob("*.jpg"):

            image = cv2.imread(
                str(image_path),
                cv2.IMREAD_GRAYSCALE
            )

            if image is None:
                continue

            image = cv2.resize(image, (200, 200))

            faces.append(image)
            labels.append(student_id)

    if not faces:
        print("No training images found")
        return

    recognizer.train(
        faces,
        np.array(labels, dtype=np.int32)
    )

    MODEL_PATH.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    recognizer.write(str(MODEL_PATH))

    print("Model trained successfully")
    print(f"Total images: {len(faces)}")
    print(f"Total students: {len(set(labels))}")
    print(f"Model saved at: {MODEL_PATH}")


if __name__ == "__main__":
    train_model()