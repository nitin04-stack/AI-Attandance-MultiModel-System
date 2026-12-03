import math

from config import (
    PRESENCE_SCORE_WEIGHT,
    MOVEMENT_SCORE_WEIGHT,
    INACTIVITY_SCORE_WEIGHT,
    SPEECH_SCORE_WEIGHT,
    VERY_HIGH_SCORE_THRESHOLD,
    HIGH_SCORE_THRESHOLD,
    MODERATE_SCORE_THRESHOLD,
    LOW_SCORE_THRESHOLD,
    MIN_SCORE_WEIGHT_COVERAGE
)


class EngagementScoringEngine:

    def __init__(self):

        self.weights = {

            "presence": float(PRESENCE_SCORE_WEIGHT),

            "movement": float(MOVEMENT_SCORE_WEIGHT),

            "inactivity": float(INACTIVITY_SCORE_WEIGHT),

            "speech": float(SPEECH_SCORE_WEIGHT)
        }

        if any(
            not math.isfinite(weight)
            or weight < 0
            for weight in self.weights.values()
        ):

            raise ValueError(
                "Invalid scoring weights"
            )

        if not math.isclose(
            sum(self.weights.values()),
            1.0,
            abs_tol=1e-9
        ):

            raise ValueError(
                "Scoring weights must sum to 1"
            )

        self.minimum_coverage = float(
            MIN_SCORE_WEIGHT_COVERAGE
        )

        if not 0 < self.minimum_coverage <= 1:

            raise ValueError(
                "Invalid minimum feature coverage"
            )

        thresholds = [

            float(LOW_SCORE_THRESHOLD),

            float(MODERATE_SCORE_THRESHOLD),

            float(HIGH_SCORE_THRESHOLD),

            float(VERY_HIGH_SCORE_THRESHOLD)
        ]

        if not (
            0 <= thresholds[0]
            < thresholds[1]
            < thresholds[2]
            < thresholds[3]
            <= 100
        ):

            raise ValueError(
                "Invalid activity thresholds"
            )

    # ======================================
    # VALIDATE FEATURE VALUE
    # ======================================

    def validate_value(self, value):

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

        if not 0 <= value <= 100:
            return None

        return value

    # ======================================
    # CLASSIFY ACTIVITY SCORE
    # ======================================

    def classify_score(self, score):

        score = self.validate_value(score)

        if score is None:
            return "Insufficient Data"

        if score >= VERY_HIGH_SCORE_THRESHOLD:
            return "Very High"

        if score >= HIGH_SCORE_THRESHOLD:
            return "High"

        if score >= MODERATE_SCORE_THRESHOLD:
            return "Moderate"

        if score >= LOW_SCORE_THRESHOLD:
            return "Low"

        return "Very Low"

    # ======================================
    # CALCULATE ACTIVITY SCORE
    # ======================================

    def calculate_score(self, context):

        mode = context.get("mode")

        presence = self.validate_value(
            context.get("presence_ratio")
        )

        movement = self.validate_value(
            context.get("movement_ratio")
        )

        inactivity = self.validate_value(
            context.get("low_movement_ratio")
        )

        speech = self.validate_value(
            context.get("speech_ratio")
        )

        # Do not use visual features
        # when visual observations are unavailable

        if mode == "Audio Only":

            presence = None
            movement = None
            inactivity = None

        elif mode == "Visual Only":

            speech = None

        elif mode == "No Data":

            presence = None
            movement = None
            inactivity = None
            speech = None

        components = {

            "presence": presence,

            "movement": movement,

            "inactivity": (
                100 - inactivity
                if inactivity is not None
                else None
            ),

            "speech": speech
        }

        weighted_sum = 0.0
        available_weight = 0.0

        contributions = {}
        missing_features = []

        for key, value in components.items():

            weight = self.weights[key]

            if weight == 0:
                continue

            if value is None:

                missing_features.append(key)
                continue

            contribution = value * weight

            weighted_sum += contribution
            available_weight += weight

            contributions[key] = {

                "value": round(value, 2),

                "configured_weight": weight,

                "weighted_value": round(
                    contribution, 2
                )
            }

        coverage = round(
            available_weight * 100,
            2
        )

        score = None

        if (
            available_weight > 0
            and available_weight + 1e-9
            >= self.minimum_coverage
        ):

            score = round(

                min(
                    100.0,
                    max(
                        0.0,
                        weighted_sum / available_weight
                    )
                ),

                2
            )

            for key in contributions:

                contributions[key]["effective_weight"] = (

                    round(
                        self.weights[key]
                        / available_weight,
                        4
                    )
                )

        return {

            "activity_score": score,

            "activity_level": self.classify_score(
                score
            ),

            "feature_coverage": coverage,

            "missing_features": missing_features,

            "contributions": contributions,

            "measurement_type":
                "Observable Activity Index",

            "interpretation":
                "Experimental activity indicator. "
                "Not a measure of attention, learning "
                "ability or academic performance."
        }