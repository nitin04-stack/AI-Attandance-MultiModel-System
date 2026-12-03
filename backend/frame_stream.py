import os
import cv2
import time

from pathlib import Path


class FramePublisher:

    def __init__(self, fps=20):

        path = os.environ.get(
            "ATTENDANCE_FRAME_FILE"
        )

        self.path = Path(path) if path else None

        self.interval = 1.0 / max(fps, 1)

        self.last_publish = 0.0


    def publish(self, frame):

        if self.path is None:

            return

        if frame is None or frame.size == 0:

            return

        now = time.monotonic()

        if now - self.last_publish < self.interval:

            return

        self.last_publish = now


        height, width = frame.shape[:2]

        if width > 640:

            scale = 640 / width

            frame = cv2.resize(

                frame,

                (
                    640,
                    max(1, int(height * scale))
                ),

                interpolation=cv2.INTER_AREA
            )


        success, encoded = cv2.imencode(

            ".jpg",

            frame,

            [
                cv2.IMWRITE_JPEG_QUALITY,
                65
            ]
        )

        if not success:

            return

        temporary = Path(
            str(self.path) + ".tmp"
        )

        try:

            temporary.write_bytes(
                encoded.tobytes()
            )

            os.replace(
                temporary,
                self.path
            )

        except OSError:

            try:

                temporary.unlink(missing_ok=True)

            except OSError:

                pass


    def close(self):

        if self.path is None:

            return

        for path in [

            self.path,

            Path(str(self.path) + ".tmp")
        ]:

            try:

                path.unlink(missing_ok=True)

            except OSError:

                pass


frame_publisher = FramePublisher(fps=20)