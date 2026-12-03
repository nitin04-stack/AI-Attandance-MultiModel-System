import json

from pathlib import Path
from datetime import datetime

from config import (
    LLM_ENABLED,
    TEACHING_CONTEXT_LIMIT
)

from llm.ollama_client import OllamaClient

from database.db_manager import (
    get_fusion_records,
    save_teaching_suggestion,
    initialize_suggestions_table
)


class TeachingAgent:

    def __init__(self, session_id):

        self.session_id = session_id

        self.client = OllamaClient()

        self.current_suggestion = None

        self.source = None

        initialize_suggestions_table()

        prompt_path = (
            Path(__file__).resolve().parent.parent
            / "prompts"
            / "teaching_prompt.txt"
        )

        self.system_prompt = prompt_path.read_text(
            encoding="utf-8"
        )


    def get_context(self):

        records = get_fusion_records(
            self.session_id
        )

        recent_records = records[
            :TEACHING_CONTEXT_LIMIT
        ]

        context = []

        for record in reversed(recent_records):

            try:

                context.append(
                    json.loads(
                        record["context_json"]
                    )
                )

            except (
                json.JSONDecodeError,
                TypeError
            ):

                continue

        return context


    def rule_based_suggestions(self, context):

        if not context:

            return (
                "Insufficient classroom data. "
                "Collect more observations before "
                "generating teaching suggestions."
            )

        latest = context[-1]

        suggestions = []

        forward = latest.get("forward_ratio")

        low_movement = latest.get(
            "low_movement_ratio"
        )

        audio = latest.get(
            "audio_activity_ratio"
        )

        if forward is not None and forward < 50:

            suggestions.append(
                "Consider a brief comprehension check."
            )

        if (
            low_movement is not None
            and low_movement > 60
        ):

            suggestions.append(
                "If appropriate, introduce a short "
                "interactive learning activity."
            )

        if audio is not None:

            if audio > 70:

                suggestions.append(
                    "Check whether the sound activity "
                    "matches the planned classroom task."
                )

            elif audio < 30:

                suggestions.append(
                    "Invite questions or responses "
                    "if appropriate for the lesson."
                )

        if not suggestions:

            suggestions.append(
                "Continue the current lesson and "
                "periodically check understanding."
            )

        limitations = (
            "Visual and audio indicators do not "
            "directly measure student attention."
        )

        if forward is None:

            limitations += " Visual data is unavailable."

        if audio is None:

            limitations += " Audio data is unavailable."

        response = "Teaching Suggestions:\n"

        for index, suggestion in enumerate(
            suggestions, start=1
        ):

            response += (
                f"{index}. {suggestion}\n"
            )

        response += (
            f"\nData Limitations:\n{limitations}"
        )

        return response


    def generate(self):

        context = self.get_context()

        if not context:

            print("No classroom context available")

            return None

        # Send only aggregate classroom measurements
        user_prompt = (
            "Analyze the following classroom "
            "observations in chronological order "
            "and generate practical teaching "
            "recommendations.\n\n"
            + json.dumps(context, indent=2)
        )

        suggestion = None

        if LLM_ENABLED:

            print("Generating AI teaching suggestions...")

            suggestion = self.client.generate(
                system_prompt=self.system_prompt,
                user_prompt=user_prompt
            )

        if suggestion:

            self.source = "Local LLM"

        else:

            print("Using rule-based fallback")

            suggestion = (
                self.rule_based_suggestions(context)
            )

            self.source = "Rule Based"

        self.current_suggestion = suggestion

        save_teaching_suggestion(
            session_id=self.session_id,

            timestamp=datetime.now().isoformat(
                timespec="seconds"
            ),

            source=self.source,

            suggestion=suggestion,

            context_json=json.dumps(context)
        )

        return suggestion