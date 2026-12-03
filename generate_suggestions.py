from agents.teaching_agent import TeachingAgent

from database.db_manager import (
    get_fusion_records,
    initialize_fusion_table,
    initialize_suggestions_table
)


def main():

    initialize_fusion_table()

    initialize_suggestions_table()

    records = get_fusion_records()

    if not records:

        print("No classroom session data found.")

        print("Run main.py and complete a session first.")

        return

    latest_session = records[0]["session_id"]

    print(f"Session ID: {latest_session}")

    agent = TeachingAgent(latest_session)

    suggestion = agent.generate()

    if suggestion:

        print("\n==============================")
        print("MULTIMODEL AI ATTENDANCE SYSTEM TEACHING ASSISTANT")
        print("==============================\n")

        print(f"Source: {agent.source}\n")

        print(suggestion)

        print("\nSuggestions saved successfully.")


if __name__ == "__main__":

    main()