from fusion.reasoning_engine import ReasoningEngine


class FusionEngine:

    def __init__(self):

        self.reasoning_engine = ReasoningEngine()

    def fuse(
        self,
        visual,
        audio,
        attendance,
        previous=None
    ):

        if visual is not None and audio is not None:

            mode = "Multimodal"

        elif visual is not None:

            mode = "Visual Only"

        elif audio is not None:

            mode = "Audio Only"

        else:

            mode = "No Data"

        visual = visual or {}
        audio = audio or {}

        context = {

            "mode": mode,

            "present_count": attendance,

            "observed_faces":
                visual.get("observed_faces"),

            "forward_ratio":
                visual.get("forward_ratio"),

            "movement_ratio":
                visual.get("movement_ratio"),

            "low_movement_ratio":
                visual.get("low_movement_ratio"),

            "rms_energy":
                audio.get("rms_energy"),

            "zero_crossing_rate":
                audio.get("zero_crossing_rate"),

            "speech_ratio":
                audio.get("speech_ratio"),

            "noise_ratio":
                audio.get("noise_ratio"),

            "silence_ratio":
                audio.get("silence_ratio"),

            "audio_activity_ratio":
                audio.get("activity_ratio"),

            "sound_level_dbfs":
                audio.get("sound_level_dbfs"),

            "ambient_noise_dbfs":
                audio.get("ambient_noise_dbfs"),

            "amplitude_variation":
                audio.get("amplitude_variation")
        }

        if (
            previous is not None
            and previous.get("mode") != mode
        ):

            previous = None

        reasoning = self.reasoning_engine.analyze(

            context=context,

            previous=previous
        )

        context["insights"] = reasoning["insights"]

        context["trends"] = reasoning["trends"]

        context["limitations"] = (
            reasoning["limitations"]
        )

        context["patterns"] = [

            insight["pattern"]

            for insight in reasoning["insights"]
        ]

        return context