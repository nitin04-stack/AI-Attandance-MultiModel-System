import base64
import binascii
import shutil
import tempfile
import threading
import os

import cv2
import numpy as np

from pathlib import Path
from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel, Field

from database.db_manager import get_connection
from backend.routes.session import check_control_request
from backend.session_manager import session_manager


router = APIRouter(
    prefix="/enrollment",
    tags=["Face Enrollment"]
)

STUDENT_DB = (
    Path(__file__).resolve().parents[2]
    / "student_db"
)

STUDENT_DB.mkdir(parents=True, exist_ok=True)

enrollment_lock = threading.Lock()

face_detector = cv2.CascadeClassifier(
    cv2.data.haarcascades
    + "haarcascade_frontalface_default.xml"
)


class EnrollmentData(BaseModel):

    consent: bool

    images: list[str] = Field(
        min_length=5,
        max_length=5
    )


@router.post("/{student_id}")
def enroll_student(
    student_id: int,
    data: EnrollmentData,
    request: Request
):

    check_control_request(request)

    if not data.consent:
        raise HTTPException(
            status_code=400,
            detail="Student consent is required"
        )

    if session_manager.get_status().get("running"):
        raise HTTPException(
            status_code=409,
            detail="Stop the attendance session first"
        )

    conn = get_connection()

    try:

        student = conn.execute(
            """
            SELECT student_id FROM students
            WHERE student_id = ?
            """,
            (student_id,)
        ).fetchone()

    finally:

        conn.close()

    if not student:
        raise HTTPException(
            status_code=404,
            detail="Student not found"
        )

    with enrollment_lock:

        folder = STUDENT_DB / str(student_id)

        if folder.exists():
            raise HTTPException(
                status_code=409,
                detail="Face folder already exists. Re-enrollment is not enabled yet."
            )

        if face_detector.empty():
            raise HTTPException(
                status_code=500,
                detail="Face detector unavailable"
            )

        temp_folder = Path(
            tempfile.mkdtemp(
                prefix="enrollment_",
                dir=STUDENT_DB.parent
            )
        )

        try:

            for index, image_data in enumerate(data.images):

                if len(image_data) > 2_000_000:
                    raise HTTPException(
                        status_code=400,
                        detail="Image is too large"
                    )

                try:

                    header, encoded = image_data.split(",", 1)

                    if header != "data:image/jpeg;base64":
                        raise ValueError("Invalid format")

                    raw_image = base64.b64decode(
                        encoded,
                        validate=True
                    )

                except (ValueError, binascii.Error):

                    raise HTTPException(
                        status_code=400,
                        detail="Invalid image format"
                    )

                frame = cv2.imdecode(
                    np.frombuffer(raw_image, dtype=np.uint8),
                    cv2.IMREAD_COLOR
                )

                if frame is None:
                    raise HTTPException(
                        status_code=400,
                        detail="Invalid image"
                    )

                gray = cv2.cvtColor(
                    frame,
                    cv2.COLOR_BGR2GRAY
                )

                faces = face_detector.detectMultiScale(
                    gray,
                    scaleFactor=1.1,
                    minNeighbors=5,
                    minSize=(80, 80)
                )

                if len(faces) != 1:
                    raise HTTPException(
                        status_code=400,
                        detail=(
                            f"Sample {index + 1}: "
                            "Exactly one clear face is required"
                        )
                    )

                x, y, w, h = faces[0]

                padding = int(w * 0.15)

                x1 = max(0, x - padding)
                y1 = max(0, y - padding)

                x2 = min(
                    frame.shape[1],
                    x + w + padding
                )

                y2 = min(
                    frame.shape[0],
                    y + h + padding
                )

                face = frame[y1:y2, x1:x2]

                file_path = (
                    temp_folder
                    / f"face_{index + 1}.jpg"
                )

                saved = cv2.imwrite(
                    str(file_path),
                    face
                )

                if not saved:
                    raise HTTPException(
                        status_code=500,
                        detail="Unable to save face sample"
                    )

            os.rename(temp_folder, folder)

        finally:

            if temp_folder.exists():
                shutil.rmtree(
                    temp_folder,
                    ignore_errors=True
                )

    return {
        "status": "success",
        "message": "Face enrollment completed successfully",
        "student_id": student_id,
        "face_samples": 5
    }