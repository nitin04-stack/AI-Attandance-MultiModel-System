import math

from config import (
    MODERATE_SCORE_THRESHOLD,
    LOW_ACTIVITY_DURATION_SECONDS
)


class TemporalEngagementAnalyzer:

    def __init__(self):

        self.history = []

        self.min_audio_coverage = 50.0

    def valid_number(self, value):

        return (
            isinstance(value, (int, float))
            and not isinstance(value, bool)
            and math.isfinite(value)
        )

    def valid_percentage(self, value):

        return (
            self.valid_number(value)
            and 0 <= value <= 100
        )

    def add_window(self, context):

        scoring = context.get("scoring") or {}

        start = context["start_time"]
        end = context["end_time"]

        if not (
            self.valid_number(start)
            and self.valid_number(end)
            and 0 <= start < end
        ):

            raise ValueError(
                "Invalid analysis window"
            )

        score = scoring.get("activity_score")

        coverage = scoring.get(
            "feature_coverage", 0
        )

        mode = context.get("mode")

        audio_coverage = context.get(
            "audio_coverage"
        )

        if not self.valid_percentage(score):

            score = None

        if not self.valid_percentage(coverage):

            coverage = 0
            score = None

        if mode in (
            "Multimodal",
            "Audio Only"
        ):

            if not (
                self.valid_percentage(audio_coverage)
                and audio_coverage >=
                    self.min_audio_coverage
            ):

                score = None

        record = {

            "window_id": context["window_id"],

            "start_time": start,

            "end_time": end,

            "mode": mode,

            "activity_score": score,

            "activity_level": (
                scoring.get("activity_level")
                if score is not None
                else "Insufficient Data"
            ),

            "feature_coverage": coverage,

            "audio_coverage": audio_coverage,

            "missing_features": sorted(
                scoring.get("missing_features", [])
            )
        }

        if self.history:

            previous = self.history[-1]

            if (
                record["window_id"]
                <= previous["window_id"]
            ):

                raise ValueError(
                    "Windows must be chronological"
                )

            if (
                record["start_time"]
                < previous["end_time"] - 0.001
            ):

                raise ValueError(
                    "Analysis windows overlap"
                )

        self.history.append(record)

        return record

    def feature_signature(self, record):

        return (

            record.get("mode"),

            tuple(
                sorted(
                    record.get(
                        "missing_features", []
                    )
                )
            )
        )

    def get_low_activity_periods(self):

        periods = []

        current = None

        for record in self.history:

            score = record["activity_score"]

            is_low = (

                score is not None

                and score
                < MODERATE_SCORE_THRESHOLD
            )

            if not is_low:

                if current is not None:

                    periods.append(current)

                    current = None

                continue

            comparable = (

                current is not None

                and record["mode"]
                == current["mode"]

                and record["missing_features"]
                == current["missing_features"]

                and record["window_id"]
                == current["last_window_id"] + 1

                and math.isclose(

                    record["start_time"],

                    current["end_time"],

                    rel_tol=0,

                    abs_tol=0.001
                )
            )

            if comparable:

                current["end_time"] = (
                    record["end_time"]
                )

                current["last_window_id"] = (
                    record["window_id"]
                )

            else:

                if current is not None:

                    periods.append(current)

                current = {

                    "start_time":
                        record["start_time"],

                    "end_time":
                        record["end_time"],

                    "mode":
                        record["mode"],

                    "missing_features":
                        record["missing_features"],

                    "last_window_id":
                        record["window_id"]
                }

        if current is not None:

            periods.append(current)

        result = []

        for period in periods:

            duration = (

                period["end_time"]

                - period["start_time"]
            )

            if duration >= LOW_ACTIVITY_DURATION_SECONDS:

                result.append({

                    **period,

                    "duration": round(duration, 4)
                })

        return result

    def summarize_records(self, records):

        if not records:

            return {

                "average_activity_score": None,

                "peak_activity_window": None,

                "lowest_activity_window": None
            }

        total_duration = sum(

            record["end_time"]
            - record["start_time"]

            for record in records
        )

        average = (

            sum(

                record["activity_score"]

                * (
                    record["end_time"]
                    - record["start_time"]
                )

                for record in records

            ) / total_duration

            if total_duration > 0

            else None
        )

        return {

            "average_activity_score": (
                round(average, 2)
                if average is not None
                else None
            ),

            "peak_activity_window": max(

                records,

                key=lambda r: r["activity_score"]
            ),

            "lowest_activity_window": min(

                records,

                key=lambda r: r["activity_score"]
            )
        }

    def get_summary(self):

        valid = [

            record

            for record in self.history

            if record["activity_score"] is not None
        ]

        groups = {}

        for record in valid:

            signature = self.feature_signature(
                record
            )

            groups.setdefault(
                signature, []
            ).append(record)

        comparable = len(groups) == 1

        summary = self.summarize_records(

            valid if comparable else []
        )

        grouped_summaries = []

        for signature, records in groups.items():

            grouped_summaries.append({

                "mode": signature[0],

                "missing_features":
                    list(signature[1]),

                "valid_windows": len(records),

                **self.summarize_records(records)
            })

        return {

            "status": (

                "Available"

                if comparable

                else "Mixed Feature Sets"

                if valid

                else "Insufficient Data"
            ),

            "total_windows": len(self.history),

            "valid_windows": len(valid),

            **summary,

            "extended_low_activity_periods":
                self.get_low_activity_periods(),

            "comparable_feature_sets":
                comparable,

            "grouped_summaries":
                grouped_summaries,

            "timeline": self.history.copy(),

            "interpretation":
                "Observable activity requires "
                "classroom context and is not "
                "an attention rating."
        }