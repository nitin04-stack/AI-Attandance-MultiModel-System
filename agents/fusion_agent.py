import time
import json

from datetime import datetime

from config import (
    FUSION_CHECK_INTERVAL,
    FUSION_ALIGNMENT_TOLERANCE,
    FUSION_WAIT_SECONDS
)

from fusion.fusion_engine import FusionEngine

from database.db_manager import (
    get_session_signals,
    save_fusion_record
)


class FusionAgent:

    def __init__(self, session_id):

        self.session_id = session_id

        self.engine = FusionEngine()

        self.current_context = None

        self.last_check = 0

        self.used_visual = set()

        self.used_audio = set()


    def timestamp_difference(self, first, second):

        first_time = datetime.fromisoformat(first)

        second_time = datetime.fromisoformat(second)

        return abs(
            (first_time - second_time).total_seconds()
        )


    def is_expired(self, record):

        timestamp = datetime.fromisoformat(
            record["timestamp"]
        )

        age = (
            datetime.now() - timestamp
        ).total_seconds()

        return age >= FUSION_WAIT_SECONDS

    def save_context(self, visual, audio, attendance):

        timestamps = [
            record["timestamp"]
            for record in (visual, audio)
            if record is not None
        ]

        if not timestamps:
            return

        timestamp = max(timestamps)

        previous = self.current_context

        # Only compare chronological observations
        # from the same modality configuration
        if previous is not None:

            if visual is not None and audio is not None:
                mode = "Multimodal"
            elif visual is not None:
                mode = "Visual Only"
            else:
                mode = "Audio Only"

            if (
                previous.get("timestamp", "") >= timestamp
                or previous.get("mode") != mode
            ):
                previous = None

        context = self.engine.fuse(
            visual=visual,
            audio=audio,
            attendance=attendance,
            previous=previous
        )

        if context is None:
            return

        visual_id = (
            visual["engagement_id"]
            if visual is not None
            else None
        )

        audio_id = (
            audio["audio_id"]
            if audio is not None
            else None
        )

        context["session_id"] = self.session_id

        context["timestamp"] = timestamp

        save_fusion_record(

            session_id=self.session_id,

            timestamp=timestamp,

            mode=context["mode"],

            present_count=attendance,

            visual_id=visual_id,

            audio_id=audio_id,

            context_json=json.dumps(context)
        )

        if visual_id is not None:
            self.used_visual.add(visual_id)

        if audio_id is not None:
            self.used_audio.add(audio_id)

        if (
            self.current_context is None
            or timestamp >= self.current_context.get(
                "timestamp", ""
            )
        ):
            self.current_context = context

        print(f'Fusion saved: {context["mode"]}')

        for insight in context["insights"]:

            print(
                f'{insight["rule_id"]}: '
                f'{insight["pattern"]}'
            )

        for trend in context["trends"]:

            print(
                f'Trend: {trend["feature"]} - '
                f'{trend["direction"]}'
            )

    def process(self, attendance, force=False):

        now = time.monotonic()

        if not force:

            if (
                now - self.last_check
                < FUSION_CHECK_INTERVAL
            ):

                return self.current_context

        self.last_check = now

        visual_rows, audio_rows = (
            get_session_signals(self.session_id)
        )

        visual_rows = [
            row for row in visual_rows

            if row["engagement_id"]
            not in self.used_visual
        ]

        audio_rows = [
            row for row in audio_rows

            if row["audio_id"]
            not in self.used_audio
        ]

        # Match visual windows with audio windows
        for visual in visual_rows:

            candidates = [

                audio for audio in audio_rows

                if audio["audio_id"]
                not in self.used_audio

                and self.timestamp_difference(
                    visual["timestamp"],
                    audio["timestamp"]
                ) <= FUSION_ALIGNMENT_TOLERANCE
            ]

            if candidates:

                best_audio = min(

                    candidates,

                    key=lambda audio:
                    self.timestamp_difference(
                        visual["timestamp"],
                        audio["timestamp"]
                    )
                )

                self.save_context(
                    visual,
                    best_audio,
                    attendance
                )

            elif force or self.is_expired(visual):

                self.save_context(
                    visual,
                    None,
                    attendance
                )

        # Handle audio windows without visual data
        for audio in audio_rows:

            if audio["audio_id"] in self.used_audio:

                continue

            if force or self.is_expired(audio):

                self.save_context(
                    None,
                    audio,
                    attendance
                )

        return self.current_context


    def end_session(self, attendance):

        self.process(
            attendance=attendance,
            force=True
        )

        print("Multimodal fusion completed")