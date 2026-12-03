import librosa
import numpy as np

from audio.audio_preprocessing import (
    AudioPreprocessor
)

from audio.speech_detection import (
    SpeechDetector
)

from config import (
    AUDIO_SAMPLE_RATE,
    AUDIO_HIGH_LEVEL_DB
)


class AudioFeatureExtractor:

    def __init__(self):

        self.preprocessor = AudioPreprocessor()

        self.speech_detector = SpeechDetector()


    def extract_features(self, audio):

        # Normalize input waveform
        audio = self.preprocessor.normalize_audio(
            audio,
            original_sr=AUDIO_SAMPLE_RATE
        )

        if audio is None or len(audio) == 0:

            return None

        # RMS energy
        rms = float(
            np.sqrt(np.mean(audio ** 2))
        )

        # Digital sound level in dBFS
        sound_level = float(
            20 * np.log10(
                max(rms, 1e-6)
            )
        )

        # Peak amplitude
        peak = float(
            np.max(np.abs(audio))
        )

        # Amplitude variation
        amplitude_variation = float(
            np.std(np.abs(audio))
        )

        # Short-time signal features
        zcr = float(
            np.mean(
                librosa.feature.zero_crossing_rate(
                    audio
                )
            )
        )

        # Speech and noise analysis
        speech_metrics = (
            self.speech_detector.detect(audio)
        )

        if speech_metrics is None:

            return None

        speech_ratio = speech_metrics[
            "speech_ratio"
        ]

        silence_ratio = speech_metrics[
            "silence_ratio"
        ]

        noise_ratio = speech_metrics[
            "noise_ratio"
        ]

        activity_ratio = (
            100 - silence_ratio
        )

        if speech_ratio >= 50:

            activity = "Speech dominant"

        elif noise_ratio >= 50:

            activity = "Background sound dominant"

        elif silence_ratio >= 70:

            activity = "Mostly quiet"

        else:

            activity = "Mixed audio activity"

        if sound_level >= AUDIO_HIGH_LEVEL_DB:

            sound_status = "High digital sound level"

        else:

            sound_status = "Below high-level threshold"

        return {

            "rms_energy": round(rms, 6),

            "zero_crossing_rate": round(zcr, 6),

            "peak_amplitude": round(peak, 6),

            "amplitude_variation": round(
                amplitude_variation, 6
            ),

            "sound_level_dbfs": round(
                sound_level, 2
            ),

            "ambient_noise_dbfs": speech_metrics[
                "ambient_noise_dbfs"
            ],

            "speech_ratio": speech_ratio,

            "silence_ratio": silence_ratio,

            "noise_ratio": noise_ratio,

            "activity_ratio": round(
                activity_ratio, 2
            ),

            "is_silent": silence_ratio >= 70,

            "activity": activity,

            "sound_status": sound_status,

            "analyzed_frames": speech_metrics[
                "analyzed_frames"
            ]
        }


    # Multimodel AI Attendance System-style method
    def analyze_audio_chunk(self, audio_data):

        return self.extract_features(audio_data)