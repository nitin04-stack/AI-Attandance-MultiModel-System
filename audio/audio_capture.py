import sounddevice as sd
import queue
import time

from config import (
    AUDIO_SAMPLE_RATE,
    AUDIO_BLOCK_SECONDS,
    AUDIO_DEVICE
)

from audio.audio_preprocessing import (
    AudioPreprocessor
)


class AudioCapture:

    def __init__(self):

        self.sample_rate = AUDIO_SAMPLE_RATE

        self.block_size = int(
            self.sample_rate * AUDIO_BLOCK_SECONDS
        )

        self.audio_queue = queue.Queue(maxsize=10)

        self.preprocessor = AudioPreprocessor()

        self.stream = None

        self.stream_start = None

        self.segment_id = 0


    def audio_callback(
        self,
        indata,
        frames,
        time_info,
        status
    ):

        # Estimate capture start using device timestamps
        latency = (
            time_info.currentTime
            - time_info.inputBufferAdcTime
        )

        capture_start = time.monotonic() - latency

        if status.input_overflow:
            return

        try:

            self.audio_queue.put_nowait({
                "audio": indata.copy(),

                "capture_start": capture_start
            })

        except queue.Full:

            pass


    def start(self, session_start=None):

        self.stream = sd.InputStream(

            samplerate=self.sample_rate,

            blocksize=self.block_size,

            channels=1,

            dtype="float32",

            device=AUDIO_DEVICE,

            callback=self.audio_callback
        )

        self.stream_start = (
            session_start
            if session_start is not None
            else time.monotonic()
        )

        try:

            self.stream.start()

        except Exception:

            self.stream.close()

            self.stream = None

            raise

        print("Microphone started successfully")


    def read_segment(self):

        try:

            item = self.audio_queue.get_nowait()

        except queue.Empty:

            return None

        audio = self.preprocessor.normalize_audio(
            item["audio"],
            original_sr=self.sample_rate
        )

        if audio is None:

            return None

        start_time = (
            item["capture_start"]
            - self.stream_start
        )

        self.segment_id += 1

        return self.preprocessor.create_segment(

            audio=audio,

            start_time=start_time,

            segment_id=self.segment_id
        )


    def read_audio(self):

        # Compatibility with previous AudioAgent
        segment = self.read_segment()

        if segment is None:

            return None

        return segment["waveform"]


    def stop(self):

        if self.stream is not None:

            try:

                self.stream.stop()

            finally:

                self.stream.close()

                self.stream = None

        print("Microphone stopped")