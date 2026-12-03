import cv2
import time
import threading
import os


class VideoCapture:

    def __init__(self, source=0):

        self.source = source

        self.camera = None

        self.latest_frame = None

        self.latest_timestamp = 0.0

        self.frame_id = 0

        self.last_read_id = -1

        self.closed = False

        self.stop_event = threading.Event()

        self.condition = threading.Condition()


        if isinstance(source, int) and os.name == "nt":

            self.camera = cv2.VideoCapture(
                source,
                cv2.CAP_DSHOW
            )

            if not self.camera.isOpened():

                self.camera.release()

                self.camera = cv2.VideoCapture(source)

        else:

            self.camera = cv2.VideoCapture(source)


        if not self.camera.isOpened():

            self.camera.release()

            raise RuntimeError(
                "Unable to open video source"
            )


        self.camera.set(
            cv2.CAP_PROP_FRAME_WIDTH,
            640
        )

        self.camera.set(
            cv2.CAP_PROP_FRAME_HEIGHT,
            480
        )

        self.camera.set(
            cv2.CAP_PROP_FPS,
            30
        )

        self.camera.set(
            cv2.CAP_PROP_BUFFERSIZE,
            1
        )


        self.worker = threading.Thread(

            target=self._capture_loop,

            daemon=True
        )

        self.worker.start()

        print("Threaded camera initialized")


    def _capture_loop(self):

        try:

            while not self.stop_event.is_set():

                success, frame = self.camera.read()

                if not success:

                    if not isinstance(self.source, int):

                        break

                    self.stop_event.wait(0.05)

                    continue


                with self.condition:

                    self.latest_frame = frame

                    self.latest_timestamp = time.monotonic()

                    self.frame_id += 1

                    self.condition.notify_all()


                if not isinstance(self.source, int):

                    fps = self.camera.get(
                        cv2.CAP_PROP_FPS
                    ) or 25

                    self.stop_event.wait(
                        1 / max(fps, 1)
                    )

        finally:

            with self.condition:

                self.closed = True

                self.condition.notify_all()


    def read_frame(self, timeout=5.0):

        deadline = time.monotonic() + timeout

        with self.condition:

            while (

                self.latest_frame is None

                or self.frame_id == self.last_read_id
            ):

                if self.closed:

                    return None

                remaining = deadline - time.monotonic()

                if remaining <= 0:

                    return None

                self.condition.wait(remaining)


            if (
                time.monotonic() - self.latest_timestamp
                > timeout
            ):

                return None


            self.last_read_id = self.frame_id

            return self.latest_frame.copy()


    def release(self):

        self.stop_event.set()

        self.worker.join(timeout=5)

        if self.worker.is_alive():

            raise RuntimeError(
                "Camera capture thread did not stop"
            )

        self.camera.release()

        with self.condition:

            self.latest_frame = None

            self.closed = True

            self.condition.notify_all()

        print("Camera released")