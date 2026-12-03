import math

from config import (
    VISUAL_MODALITY_WEIGHT,
    AUDIO_MODALITY_WEIGHT
)

from fusion.engagement_scoring import (
    EngagementScoringEngine
)

from fusion.temporal_analysis import (
    TemporalEngagementAnalyzer
)

from fusion.fusion_engine import FusionEngine


class FeatureAggregator:

    def __init__(self):

        self.engine = FusionEngine()

        self.previous_context = None

        self.scoring_engine = (
            EngagementScoringEngine()
        )

        self.temporal_analyzer = (
            TemporalEngagementAnalyzer()
        )

    # ======================================
    # VALIDATE NUMERICAL VALUES
    # ======================================

    def valid_number(self, value):

        if value is None or isinstance(value, bool):
            return None

        try:

            value = float(value)

        except (
            TypeError,
            ValueError,
            OverflowError
        ):

            return None

        if not math.isfinite(value):
            return None

        return value

    # ======================================
    # WEIGHTED FEATURE AVERAGE
    # ======================================

    def weighted_average(self, records, key):

        values = []

        for record in records:

            value = self.valid_number(
                record["features"].get(key)
            )

            weight = self.valid_number(
                record.get("weight")
            )

            if (
                value is None
                or weight is None
                or weight <= 0
            ):
                continue

            if key.endswith("_ratio"):

                if not 0 <= value <= 100:
                    continue

            elif key in (
                "rms_energy",
                "zero_crossing_rate",
                "amplitude_variation"
            ):

                if not 0 <= value <= 1:
                    continue

            values.append(
                (value, weight)
            )

        if not values:
            return None

        total_weight = sum(
            weight
            for _, weight in values
        )

        return round(

            sum(
                value * weight
                for value, weight in values
            ) / total_weight,

            4
        )

    # ======================================
    # DECIBEL AGGREGATION
    # ======================================

    def aggregate_db(self, records, key):

        values = []

        for record in records:

            value = self.valid_number(
                record["features"].get(key)
            )

            weight = self.valid_number(
                record.get("weight")
            )

            if (
                value is None
                or weight is None
                or weight <= 0
            ):
                continue

            if not -160 <= value <= 0:
                continue

            power = 10 ** (value / 10)

            values.append(
                (power, weight)
            )

        if not values:
            return None

        total_weight = sum(
            weight
            for _, weight in values
        )

        power = sum(

            value * weight

            for value, weight in values

        ) / total_weight

        return round(

            10 * math.log10(
                max(power, 1e-16)
            ),

            2
        )

    # ======================================
    # VISUAL AGGREGATION
    # ======================================

    def aggregate_visual(self, records):

        if not records:
            return None

        observed_faces = []

        for record in records:

            count = self.valid_number(
                record["features"].get(
                    "observed_faces"
                )
            )

            if (
                count is not None
                and count >= 0
                and count.is_integer()
            ):

                observed_faces.append(
                    int(count)
                )

        result = {

            "observed_faces": (
                max(observed_faces)
                if observed_faces else None
            ),

            "forward_ratio": self.weighted_average(
                records,
                "forward_ratio"
            ),

            "movement_ratio": self.weighted_average(
                records,
                "movement_ratio"
            ),

            "low_movement_ratio":
                self.weighted_average(
                    records,
                    "low_movement_ratio"
                )
        }

        if all(
            value is None
            for value in result.values()
        ):
            return None

        return result

    # ======================================
    # AUDIO AGGREGATION
    # ======================================

    def aggregate_audio(self, records):

        if not records:
            return None

        keys = [

            "rms_energy",

            "zero_crossing_rate",

            "speech_ratio",

            "noise_ratio",

            "silence_ratio",

            "activity_ratio",

            "amplitude_variation"
        ]

        result = {

            key: self.weighted_average(
                records,
                key
            )

            for key in keys
        }

        result["sound_level_dbfs"] = (
            self.aggregate_db(
                records,
                "sound_level_dbfs"
            )
        )

        result["ambient_noise_dbfs"] = (
            self.aggregate_db(
                records,
                "ambient_noise_dbfs"
            )
        )

        if all(
            value is None
            for value in result.values()
        ):
            return None

        return result

    # ======================================
    # MODALITY WEIGHTS
    # ======================================

    def get_modality_weights(self, visual, audio):

        configured_visual = float(
            VISUAL_MODALITY_WEIGHT
        )

        configured_audio = float(
            AUDIO_MODALITY_WEIGHT
        )

        if any(

            not math.isfinite(weight)
            or weight < 0

            for weight in (
                configured_visual,
                configured_audio
            )
        ):

            raise ValueError(
                "Invalid modality weights"
            )

        visual_weight = (
            configured_visual
            if visual is not None else 0.0
        )

        audio_weight = (
            configured_audio
            if audio is not None else 0.0
        )

        total = visual_weight + audio_weight

        if total <= 0:

            return {
                "visual": 0.0,
                "audio": 0.0
            }

        return {

            "visual": visual_weight / total,

            "audio": audio_weight / total
        }

    # ======================================
    # MULTIMODAL FEATURE FUSION
    # ======================================

    def aggregate(self, window, attendance_data):

        duration = (
            window["end_time"]
            - window["start_time"]
        )

        if (
            not math.isfinite(duration)
            or duration <= 0
        ):
            return None

        visual_records = window["visual"]

        audio_records = window["audio"]

        visual = self.aggregate_visual(
            visual_records
        )

        audio = self.aggregate_audio(
            audio_records
        )

        presence = (
            self.scoring_engine.validate_value(
                attendance_data.get(
                    "presence_ratio"
                )
            )
        )

        # Preserve windows with verified presence
        # even when head-pose data is unavailable

        if (
            visual is None
            and presence is not None
            and presence > 0
        ):

            visual = {

                "observed_faces": None,

                "forward_ratio": None,

                "movement_ratio": None,

                "low_movement_ratio": None
            }

        if visual is None and audio is None:

            self.previous_context = None

            return None

        expected_mode = (

            "Multimodal"

            if visual is not None
            and audio is not None

            else "Visual Only"

            if visual is not None

            else "Audio Only"
        )

        previous = self.previous_context

        if previous is not None:

            if (
                previous["mode"] != expected_mode
                or previous["window_id"] + 1
                != window["window_id"]
            ):

                previous = None

        context = self.engine.fuse(

            visual=visual,

            audio=audio,

            attendance=attendance_data.get(
                "present_count", 0
            ),

            previous=previous
        )

        if context is None:
            return None

        context["window_id"] = window["window_id"]

        context["start_time"] = window["start_time"]

        context["end_time"] = window["end_time"]

        context["modality_weights"] = (
            self.get_modality_weights(
                visual,
                audio
            )
        )

        context["attendance_summary"] = {

            "present_count": attendance_data.get(
                "present_count", 0
            ),

            "total_presence_seconds":
                attendance_data.get(
                    "total_presence_seconds"
                ),

            "average_presence_seconds":
                attendance_data.get(
                    "average_presence_seconds"
                )
        }

        context["visual_sample_count"] = len(
            visual_records
        )

        context["audio_sample_count"] = len(
            audio_records
        )

        audio_seconds = 0.0

        for record in audio_records:

            weight = self.valid_number(
                record.get("weight")
            )

            if weight is not None and weight > 0:

                audio_seconds += weight

        context["audio_observed_seconds"] = round(

            min(duration, audio_seconds),

            4
        )

        context["audio_coverage"] = round(

            min(
                100.0,
                audio_seconds / duration * 100
            ),

            2
        )

        context["modalities"] = {

            "visual": visual,

            "audio": audio
        }

        # Missing visual observations are not zero

        context["presence_ratio"] = (

            presence

            if visual is not None

            else None
        )

        if (
            audio is not None
            and context["audio_coverage"] < 50
        ):

            context["limitations"].append(
                "Audio covers less than half "
                "of this analysis window."
            )

        if visual is not None and not visual_records:

            context["limitations"].append(
                "Verified presence is available, "
                "but head-pose measurements "
                "are unavailable."
            )

        context["scoring"] = (
            self.scoring_engine.calculate_score(
                context
            )
        )

        # Update final reasoning

        reasoning = self.engine.reasoning_engine.analyze(
            context=context,
            previous=previous
        )

        context["insights"] = reasoning["insights"]
        context["trends"] = reasoning["trends"]

        context["patterns"] = [
            item["pattern"]
            for item in reasoning["insights"]
        ]

        context["limitations"] = list(dict.fromkeys(
            context["limitations"]
            + reasoning["limitations"]
        ))

        if (
            context["mode"] in (
                "Multimodal", "Audio Only"
            )
            and context["audio_coverage"] < 50
        ):

            context["scoring"]["activity_score"] = None

            context["scoring"]["activity_level"] = (
                "Insufficient Data"
            )

            context["trends"] = []

        self.temporal_analyzer.add_window(
            context
        )

        self.previous_context = context

        return context