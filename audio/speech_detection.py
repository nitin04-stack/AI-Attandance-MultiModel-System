import numpy as np
import webrtcvad

from config import (
    AUDIO_SAMPLE_RATE,
    VAD_MODE,
    VAD_FRAME_MS,
    AUDIO_QUIET_DB
)


class SpeechDetector:

    def __init__(self):

        self.sample_rate = AUDIO_SAMPLE_RATE

        self.frame_ms = VAD_FRAME_MS

        self.frame_size = int(
            self.sample_rate * self.frame_ms / 1000
        )

        self.vad = webrtcvad.Vad(VAD_MODE)


    def detect(self, audio):

        audio = np.asarray(
            audio,
            dtype=np.float32
        ).reshape(-1)

        audio = np.clip(audio, -1.0, 1.0)

        speech_frames = 0
        quiet_frames = 0
        noise_frames = 0
        total_frames = 0

        noise_energy = []

        # Analyze short-time audio frames
        for start in range(
            0, len(audio), self.frame_size
        ):

            frame = audio[
                start:start + self.frame_size
            ]

            if len(frame) != self.frame_size:
                continue

            power = float(
                np.mean(frame ** 2)
            )

            db = 10 * np.log10(
                max(power, 1e-12)
            )

            # Convert float32 waveform to PCM16
            pcm = (
                frame * 32767
            ).astype("<i2").tobytes()

            is_speech = self.vad.is_speech(
                pcm,
                self.sample_rate
            )

            total_frames += 1

            if is_speech:

                speech_frames += 1

            elif db < AUDIO_QUIET_DB:

                quiet_frames += 1

                noise_energy.append(power)

            else:

                noise_frames += 1

                noise_energy.append(power)

        if total_frames == 0:

            return None

        speech_ratio = (
            speech_frames / total_frames * 100
        )

        silence_ratio = (
            quiet_frames / total_frames * 100
        )

        noise_ratio = (
            noise_frames / total_frames * 100
        )

        ambient_noise_db = None

        if noise_energy:

            ambient_noise_db = float(
                10 * np.log10(
                    max(
                        np.mean(noise_energy),
                        1e-12
                    )
                )
            )

        return {

            "speech_ratio": round(
                speech_ratio, 2
            ),

            "silence_ratio": round(
                silence_ratio, 2
            ),

            "noise_ratio": round(
                noise_ratio, 2
            ),

            "ambient_noise_dbfs": (
                round(ambient_noise_db, 2)
                if ambient_noise_db is not None
                else None
            ),

            "analyzed_frames": total_frames
        }