import sqlite3
import os

from datetime import datetime
from pathlib import Path

from database.db_manager import get_connection


def backup_database():

    backup_dir = (

        Path(os.environ.get(
            "LOCALAPPDATA",
            str(Path.home())
        ))

        / "MultimodelAttendance"

        / "backups"
    )

    backup_dir.mkdir(
        parents=True,
        exist_ok=True
    )

    filename = (

        "attendance_"

        + datetime.now().strftime(
            "%Y%m%d_%H%M%S"
        )

        + ".db"
    )

    destination = backup_dir / filename

    source = get_connection()

    target = sqlite3.connect(destination)

    try:

        source.backup(target)

        result = target.execute(
            "PRAGMA integrity_check"
        ).fetchone()

        if result[0] != "ok":

            raise RuntimeError(
                "Backup integrity check failed"
            )

        print("Database backup successful")

        print(destination)

    finally:

        target.close()

        source.close()


if __name__ == "__main__":

    backup_database()