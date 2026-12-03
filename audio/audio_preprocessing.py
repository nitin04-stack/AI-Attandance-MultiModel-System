import numpy as np
import librosa

from config import (
    AUDIO_SAMPLE_RATE,
    AUDIO_BLOCK_SECONDS
)


class AudioPreprocessor:

    def __init__(self):

        self.sample_rate = AUDIO_SAMPLE_RATE

        self.window_seconds = AUDIO_BLOCK_SECONDS

        self.window_size = int(
            self.sample_rate * self.window_seconds
        )


    def normalize_audio(
        self, audio_data, original_sr=16000
    ):

        # Convert raw PCM bytes to waveform
        if isinstance(audio_data, bytes):

            audio = np.frombuffer(
                audio_data,
                dtype="<i2"
            ).astype(np.float32) / 32768.0

        else:

            audio = np.asarray(audio_data)

            if np.issubdtype(audio.dtype, np.integer):

                info = np.iinfo(audio.dtype)

                if info.min == 0:
                    midpoint = (info.max + 1) / 2
                    audio = (
                        audio.astype(np.float32)
                        - midpoint
                    ) / midpoint

                else:
                    scale = max(
                        abs(info.min), info.max
                    )

                    audio = (
                        audio.astype(np.float32)
                        / scale
                    )

            else:

                audio = audio.astype(np.float32)

        if audio.size == 0:

            return None

        # Convert multi-channel audio to mono
        # Expected shape: samples x channels
        if audio.ndim == 2:

            audio = np.mean(audio, axis=1)

        if audio.ndim != 1:

            raise ValueError(
                "Invalid audio dimensions"
            )

        if original_sr <= 0:

            raise ValueError(
                "Invalid sample rate"
            )

        # Normalize sampling rate
        if original_sr != self.sample_rate:

            audio = librosa.resample(
                audio,
                orig_sr=original_sr,
                target_sr=self.sample_rate
            )

        # Handle invalid values
        audio = np.nan_to_num(
            audio,
            nan=0.0,
            posinf=1.0,
            neginf=-1.0
        )

        # Keep waveform in valid amplitude range
        audio = np.clip(audio, -1.0, 1.0)

        return audio.astype(np.float32)


    def create_segment(
        self,
        audio,
        start_time,
        segment_id
    ):

        if audio is None or len(audio) == 0:

            return None

        duration = len(audio) / self.sample_rate

        rms = float(
            np.sqrt(np.mean(audio ** 2))
        )

        peak = float(
            np.max(np.abs(audio))
        )

        return {
            "segment_id": segment_id,

            "start_time": round(start_time, 4),

            "end_time": round(
                start_time + duration, 4
            ),

            "duration": round(duration, 4),

            "sample_rate": self.sample_rate,

            "channels": 1,

            "sample_count": len(audio),

            "rms_amplitude": round(rms, 6),

            "peak_amplitude": round(peak, 6),

            "waveform": audio
        }


    def segment_audio(
        self,
        audio_data,
        original_sr=16000
    ):

        audio = self.normalize_audio(
            audio_data,
            original_sr
        )

        if audio is None:

            return []

        segments = []

        segment_id = 1

        for start in range(
            0, len(audio), self.window_size
        ):

            chunk = audio[
                start:start + self.window_size
            ]

            segment = self.create_segment(
                audio=chunk,

                start_time=start / self.sample_rate,

                segment_id=segment_id
            )

            if segment is not None:

                segments.append(segment)

                segment_id += 1

        return segments