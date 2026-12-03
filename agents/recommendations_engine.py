import math
import time

from config import (
    RECOMMENDATION_LOW_SCORE,
    RECOMMENDATION_PEAK_SCORE,
    RECOMMENDATION_DROP_THRESHOLD,
    RECOMMENDATION_NOISE_THRESHOLD,
    RECOMMENDATION_HIGH_SPEECH,
    RECOMMENDATION_LOW_DURATION,
    RECOMMENDATION_COOLDOWN,
    RECOMMENDATION_MIN_COVERAGE
)


class RecommendationsEngine:

    def __init__(self):

        self.last_recommendations = {}

        self.previous_time = None

        self.min_audio_coverage = 50.0

    # ==========================================
    # VALIDATE NUMERICAL VALUES
    # ==========================================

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

    # ==========================================
    # ADD RECOMMENDATION WITH COOLDOWN
    # ==========================================

    def add_recommendation(
        self,
        recommendations,
        rule_id,
        rec_type,
        message,
        evidence,
        now
    ):

        last_time = self.last_recommendations.get(
            rule_id
        )

        if last_time is not None:

            if (
                now - last_time
                < RECOMMENDATION_COOLDOWN
            ):

                return False

        recommendations.append({

            "rule_id": rule_id,

            "type": rec_type,

            "message": message,

            "evidence": evidence
        })

        self.last_recommendations[rule_id] = now

        return True

    # ==========================================
    # CHECK SCORE AVAILABILITY
    # ==========================================

    def score_is_available(self, context):

        scoring = context.get("scoring") or {}

        score = scoring.get("activity_score")

        coverage = scoring.get(
            "feature_coverage"
        )

        return (

            self.valid_percentage(score)

            and self.valid_percentage(coverage)

            and coverage >=
                RECOMMENDATION_MIN_COVERAGE
        )

    # ==========================================
    # CHECK AUDIO OBSERVATION COVERAGE
    # ==========================================

    def audio_is_available(self, context):

        mode = context.get("mode")

        coverage = context.get(
            "audio_coverage"
        )

        return (

            mode in (
                "Multimodal",
                "Audio Only"
            )

            and self.valid_percentage(
                coverage
            )

            and coverage >=
                self.min_audio_coverage
        )

    # ==========================================
    # CHECK COMPARABLE WINDOWS
    # ==========================================

    def windows_are_comparable(
        self,
        current,
        previous
    ):

        if not previous:

            return False

        if not self.score_is_available(current):

            return False

        if not self.score_is_available(previous):

            return False

        if current.get("mode") != previous.get("mode"):

            return False

        current_id = current.get("window_id")

        previous_id = previous.get("window_id")

        if not (
            isinstance(current_id, int)
            and isinstance(previous_id, int)
        ):

            return False

        if current_id != previous_id + 1:

            return False

        current_start = current.get("start_time")

        previous_end = previous.get("end_time")

        if not (
            self.valid_number(current_start)
            and self.valid_number(previous_end)
        ):

            return False

        if not math.isclose(

            current_start,

            previous_end,

            rel_tol=0,

            abs_tol=0.001
        ):

            return False

        current_scoring = (
            current.get("scoring") or {}
        )

        previous_scoring = (
            previous.get("scoring") or {}
        )

        current_missing = set(
            current_scoring.get(
                "missing_features", []
            )
        )

        previous_missing = set(
            previous_scoring.get(
                "missing_features", []
            )
        )

        if current_missing != previous_missing:

            return False

        if current.get("mode") in (
            "Multimodal",
            "Audio Only"
        ):

            if not (
                self.audio_is_available(current)
                and self.audio_is_available(previous)
            ):

                return False

        return True

    # ==========================================
    # GENERATE REALTIME RECOMMENDATIONS
    # ==========================================

    def generate_realtime_recommendations(
        self,
        session_status,
        previous_context=None,
        temporal_summary=None,
        now=None
    ):

        recommendations = []

        if not isinstance(session_status, dict):

            return recommendations

        if now is None:

            now = session_status.get("end_time")

            if now is None:

                now = time.monotonic()

        if not self.valid_number(now):

            return recommendations

        if (
            self.previous_time is not None
            and now < self.previous_time
        ):

            return recommendations

        self.previous_time = now

        scoring = (
            session_status.get("scoring") or {}
        )

        score = scoring.get("activity_score")

        coverage = scoring.get(
            "feature_coverage", 0
        )

        noise = session_status.get(
            "noise_ratio"
        )

        speech = session_status.get(
            "speech_ratio"
        )

        mode = session_status.get("mode")

        audio_available = (
            self.audio_is_available(
                session_status
            )
        )

        score_available = (
            self.score_is_available(
                session_status
            )
        )

        if mode in (
            "Multimodal",
            "Audio Only"
        ) and not audio_available:

            score_available = False

        # ======================================
        # REC01: INSUFFICIENT SENSOR DATA
        # ======================================

        if not score_available:

            self.add_recommendation(

                recommendations,

                "REC01",

                "alert",

                "Complete activity data is "
                "unavailable. Check camera and "
                "microphone coverage before "
                "interpreting activity scores.",

                {

                    "mode": mode,

                    "feature_coverage": coverage,

                    "audio_coverage":
                        session_status.get(
                            "audio_coverage"
                        )
                },

                now
            )

        # ======================================
        # REC02: SUSTAINED LOW ACTIVITY
        # ======================================

        if (

            score_available

            and score < RECOMMENDATION_LOW_SCORE

            and temporal_summary is not None
        ):

            periods = temporal_summary.get(

                "extended_low_activity_periods",

                []
            )

            current_end = session_status.get(
                "end_time"
            )

            for period in periods:

                duration = period.get("duration")

                period_end = period.get(
                    "end_time"
                )

                if not (

                    self.valid_number(duration)

                    and self.valid_number(period_end)

                    and self.valid_number(current_end)
                ):

                    continue

                if (

                    duration >=
                        RECOMMENDATION_LOW_DURATION

                    and math.isclose(

                        period_end,

                        current_end,

                        rel_tol=0,

                        abs_tol=0.001
                    )

                    and not period.get(
                        "missing_features"
                    )
                ):

                    self.add_recommendation(

                        recommendations,

                        "REC02",

                        "warning",

                        "If appropriate for the "
                        "current lesson, consider "
                        "a short quiz or interactive "
                        "classroom activity.",

                        {

                            "activity_score": score,

                            "low_activity_seconds":
                                duration
                        },

                        now
                    )

                    break

        # ======================================
        # REC03: ACTIVITY SCORE DROP
        # ======================================

        if (

            score_available

            and self.windows_are_comparable(

                session_status,

                previous_context
            )
        ):

            previous_score = (
                previous_context["scoring"][
                    "activity_score"
                ]
            )

            drop = previous_score - score

            if drop >= RECOMMENDATION_DROP_THRESHOLD:

                self.add_recommendation(

                    recommendations,

                    "REC03",

                    "warning",

                    "Observable classroom activity "
                    "has decreased. Consider checking "
                    "understanding or reviewing "
                    "the current lesson pacing.",

                    {

                        "previous_score":
                            previous_score,

                        "current_score": score,

                        "score_drop": round(drop, 2)
                    },

                    now
                )

        # ======================================
        # REC04: HIGH OBSERVABLE ACTIVITY
        # ======================================

        if (

            score_available

            and score >= RECOMMENDATION_PEAK_SCORE
        ):

            self.add_recommendation(

                recommendations,

                "REC04",

                "info",

                "High observable activity was "
                "detected. Review the teaching "
                "method and check whether it "
                "supports the current learning goals.",

                {

                    "activity_score": score
                },

                now
            )

        # ======================================
        # REC05: HIGH BACKGROUND NOISE
        # ======================================

        if (

            audio_available

            and self.valid_percentage(noise)

            and noise >=
                RECOMMENDATION_NOISE_THRESHOLD
        ):

            self.add_recommendation(

                recommendations,

                "REC05",

                "warning",

                "High non-speech sound activity "
                "was detected. Check whether "
                "environmental noise is affecting "
                "classroom communication.",

                {

                    "noise_ratio": noise,

                    "audio_coverage":
                        session_status.get(
                            "audio_coverage"
                        )
                },

                now
            )

        # ======================================
        # REC06: HIGH SPEECH ACTIVITY
        # ======================================

        if (

            audio_available

            and self.valid_percentage(speech)

            and speech >=
                RECOMMENDATION_HIGH_SPEECH
        ):

            self.add_recommendation(

                recommendations,

                "REC06",

                "info",

                "High speech activity was observed. "
                "If this is a discussion period, "
                "consider inviting additional "
                "questions from the classroom.",

                {

                    "speech_ratio": speech,

                    "audio_coverage":
                        session_status.get(
                            "audio_coverage"
                        )
                },

                now
            )

        return recommendations