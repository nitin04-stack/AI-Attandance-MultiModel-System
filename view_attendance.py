import pandas as pd

from database.db_manager import (
    initialize_database,
    get_attendance_records
)


def main():

    initialize_database()

    records = get_attendance_records()

    if not records:

        print("No attendance records found")

        return


    columns = [
        "Name",
        "Roll Number",
        "Session ID",
        "Date",
        "Entry Time",
        "Last Seen Time",
        "Duration (Seconds)",
        "Status"
    ]


    df = pd.DataFrame(
        records,
        columns=columns
    )


    print("\n===== Attendance Report =====\n")

    print(df.to_string(index=False))

    print(f"\nTotal Records: {len(df)}")


    choice = input(
        "\nExport attendance to CSV? (yes/no): "
    )


    if choice.strip().lower() == "yes":

        df.to_csv(
            "attendance_report.csv",
            index=False
        )

        print("Attendance report exported successfully")


if __name__ == "__main__":

    main()