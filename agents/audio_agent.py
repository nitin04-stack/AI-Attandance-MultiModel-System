import time
import math

from datetime import datetime

from config import AUDIO_WINDOW_SECONDS

from audio.audio_features import (
    AudioFeatureExtractor
)

from database.db_manager import (
    initialize_audio_table,
    save_audio_analytics
)


class AudioAgent:

    def __init__(self, session_id):

        self.session_id = session_id

        self.extractor = AudioFeatureExtractor()

        self.samples = []

        self.window_start = time.monotonic()

        self.current_metrics = None

        initialize_audio_table()


    def analyze(self, audio):

        features = self.extractor.extract_features(
            audio
        )

        if features is None:

            return None

        self.samples.append(features)

        self.current_metrics = (
            self.calculate_metrics()
        )

        self.save_if_needed()

        return self.current_metrics


    def calculate_metrics(self):

        if not self.samples:

            return None

        # Weighted average for audio ratios
        def average(key):

            values = [
                (sample[key], sample["analyzed_frames"])
                for sample in self.samples
                if sample.get(key) is not None
            ]

            if not values:

                return None

            total_weight = sum(
                weight for _, weight in values
            )

            return round(
                sum(
                    value * weight
                    for value, weight in values
                ) / total_weight,
                4
            )

        # Average digital energy in linear scale
        def average_db(key):

            values = [
                sample[key]
                for sample in self.samples
                if sample.get(key) is not None
            ]

            if not values:

                return None

            power = sum(
                10 ** (value / 10)
                for value in values
            ) / len(values)

            return round(
                10 * math.log10(
                    max(power, 1e-12)
                ),
                2
            )

        return {

            "rms_energy": average(
                "rms_energy"
            ),

            "zero_crossing_rate": average(
                "zero_crossing_rate"
            ),

            "speech_ratio": average(
                "speech_ratio"
            ),

            "silence_ratio": average(
                "silence_ratio"
            ),

            "noise_ratio": average(
                "noise_ratio"
            ),

            "activity_ratio": average(
                "activity_ratio"
            ),

            "sound_level_dbfs": average_db(
                "sound_level_dbfs"
            ),

            "ambient_noise_dbfs": average_db(
                "ambient_noise_dbfs"
            ),

            "amplitude_variation": average(
                "amplitude_variation"
            )
        }


    def save_if_needed(self):

        now = time.monotonic()

        if (
            now - self.window_start
            >= AUDIO_WINDOW_SECONDS
        ):

            self.save_window()

            self.window_start = now


    def save_window(self):

        metrics = self.calculate_metrics()

        if metrics is None:

            return

        save_audio_analytics(

            session_id=self.session_id,

            timestamp=datetime.now().isoformat(
                timespec="seconds"
            ),

            **metrics
        )

        self.current_metrics = metrics

        self.samples.clear()

        print("Audio analytics saved")


    def end_session(self):

        self.save_window()

        print("Audio analysis completed")