import math

from config import (
    SPEECH_HIGH_THRESHOLD,
    SPEECH_LOW_THRESHOLD,
    NOISE_HIGH_THRESHOLD,
    SILENCE_HIGH_THRESHOLD,
    MIN_VISUAL_OBSERVATIONS,
    TREND_CHANGE_THRESHOLD,
    VISUAL_FORWARD_THRESHOLD
)


class ReasoningEngine:

    def valid_percentage(self, value):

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

        return value if 0 <= value <= 100 else None

    def analyze(self, context, previous=None):

        insights = []
        limitations = []
        trends = []

        mode = context.get("mode")

        keys = [

            "forward_ratio",

            "movement_ratio",

            "low_movement_ratio",

            "speech_ratio",

            "noise_ratio",

            "silence_ratio"
        ]

        features = {

            key: self.valid_percentage(
                context.get(key)
            )

            for key in keys
        }

        forward = features["forward_ratio"]

        low_movement = features["low_movement_ratio"]

        speech = features["speech_ratio"]

        noise = features["noise_ratio"]

        silence = features["silence_ratio"]

        def add_insight(
            rule_id,
            pattern,
            evidence,
            explanation
        ):

            insights.append({

                "rule_id": rule_id,

                "pattern": pattern,

                "evidence": evidence,

                "explanation": explanation
            })

        if (

            forward is not None

            and speech is not None

            and forward >= VISUAL_FORWARD_THRESHOLD

            and speech >= SPEECH_HIGH_THRESHOLD
        ):

            add_insight(

                "R01",

                "Forward-facing with speech activity",

                {

                    "forward_ratio": forward,

                    "speech_ratio": speech
                },

                "Forward-facing observations "
                "coexist with speech. This may "
                "occur during classroom instruction "
                "or discussion."
            )

        if (

            forward is not None

            and silence is not None

            and forward >= VISUAL_FORWARD_THRESHOLD

            and silence >= SILENCE_HIGH_THRESHOLD
        ):

            add_insight(

                "R02",

                "Quiet forward-facing pattern",

                {

                    "forward_ratio": forward,

                    "silence_ratio": silence
                },

                "Quiet intervals coexist with "
                "forward-facing observations."
            )

        if (

            noise is not None

            and noise >= NOISE_HIGH_THRESHOLD
        ):

            add_insight(

                "R03",

                "High non-speech sound activity",

                {

                    "noise_ratio": noise
                },

                "Non-speech sound was observed. "
                "Check the classroom environment "
                "for possible sound sources."
            )

        if (

            low_movement is not None

            and speech is not None

            and low_movement >= 60

            and speech <= SPEECH_LOW_THRESHOLD
        ):

            add_insight(

                "R04",

                "Low movement and low speech",

                {

                    "low_movement_ratio": low_movement,

                    "speech_ratio": speech
                },

                "Low movement and speech may "
                "occur during quiet classroom tasks."
            )

        if (

            forward is not None

            and speech is not None

            and forward < VISUAL_FORWARD_THRESHOLD

            and speech >= SPEECH_HIGH_THRESHOLD
        ):

            add_insight(

                "R05",

                "Mixed head directions with speech",

                {

                    "forward_ratio": forward,

                    "speech_ratio": speech
                },

                "Different head directions coexist "
                "with speech. Classroom context "
                "is needed for interpretation."
            )

        if mode == "Visual Only":

            limitations.append(
                "Audio measurements unavailable."
            )

        elif mode == "Audio Only":

            limitations.append(
                "Visual measurements unavailable."
            )

        elif mode == "No Data":

            limitations.append(
                "Sensor measurements unavailable."
            )

        if speech is None:

            limitations.append(
                "Speech measurements unavailable."
            )

        samples = context.get(
            "visual_sample_count"
        )

        if (
            isinstance(samples, int)
            and samples < MIN_VISUAL_OBSERVATIONS
        ):

            limitations.append(
                "Limited visual sampling."
            )

        if (

            previous is not None

            and previous.get("mode") == mode
        ):

            trend_features = {

                "forward_ratio":
                    "Forward-facing observations",

                "movement_ratio":
                    "Head movement",

                "speech_ratio":
                    "Speech activity",

                "noise_ratio":
                    "Non-speech sound",

                "silence_ratio":
                    "Quiet intervals"
            }

            for key, label in trend_features.items():

                current = features.get(key)

                old = self.valid_percentage(
                    previous.get(key)
                )

                if current is None or old is None:

                    continue

                change = current - old

                if abs(change) >= TREND_CHANGE_THRESHOLD:

                    trends.append({

                        "feature": label,

                        "direction": (

                            "Increased"

                            if change > 0

                            else "Decreased"
                        ),

                        "change_percentage_points":
                            round(change, 2)
                    })

        if not insights:

            add_insight(

                "R00",

                "No dominant combined pattern",

                {},

                "Available observations do not "
                "match a predefined rule."
            )

        limitations.append(

            "Observable activity does not measure "
            "attention, understanding, learning "
            "ability or individual participation."
        )

        return {

            "insights": insights,

            "trends": trends,

            "limitations": limitations
        }