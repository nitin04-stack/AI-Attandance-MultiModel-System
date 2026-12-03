import sqlite3
from pathlib import Path


# Database file location
DB_PATH = Path(__file__).parent / "attendance.db"


def get_connection():

    conn = sqlite3.connect(

        DB_PATH,

        timeout=30.0

    )

    conn.execute(
        "PRAGMA foreign_keys = ON"
    )

    conn.execute(
        "PRAGMA busy_timeout = 30000"
    )

    return conn

    conn = sqlite3.connect(DB_PATH)

    conn.execute("PRAGMA foreign_keys = ON")

    return conn


def initialize_database():

    conn = get_connection()
    conn.execute("PRAGMA journal_mode = WAL")

    conn.execute("PRAGMA synchronous = NORMAL")
    cursor = conn.cursor()

    # Create students table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS students (
            student_id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            roll_no TEXT UNIQUE NOT NULL,
            department TEXT NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)

    # Create attendance table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS attendance (
            attendance_id INTEGER PRIMARY KEY AUTOINCREMENT,
            student_id INTEGER NOT NULL,
            session_id TEXT NOT NULL,
            date TEXT NOT NULL,
            entry_time TEXT,
            exit_time TEXT,
            duration REAL DEFAULT 0,
            status TEXT DEFAULT 'Present',

            FOREIGN KEY (student_id)
            REFERENCES students(student_id),

            UNIQUE(student_id, session_id)
        )
    """)

    conn.commit()
    conn.close()

    print("Database initialized successfully")


def add_student(name, roll_no, department):

    conn = get_connection()

    try:

        cursor = conn.cursor()

        cursor.execute("""
            INSERT INTO students
            (name, roll_no, department)
            VALUES (?, ?, ?)
        """, (name, roll_no, department))

        conn.commit()

        print("Student registered successfully")

        return True

    except sqlite3.IntegrityError:

        print("Roll number already exists")

        return False

    finally:

        conn.close()


def get_all_students():

    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        SELECT student_id, name, roll_no, department
        FROM students
    """)

    students = cursor.fetchall()

    conn.close()

    return students
def save_attendance(
    student_id,
    session_id,
    date,
    entry_time,
    exit_time,
    duration
):

    conn = get_connection()

    try:

        conn.execute("""
            INSERT INTO attendance (
                student_id,
                session_id,
                date,
                entry_time,
                exit_time,
                duration,
                status
            )
            VALUES (?, ?, ?, ?, ?, ?, 'Present')

            ON CONFLICT(student_id, session_id)
            DO UPDATE SET
                exit_time = excluded.exit_time,
                duration = excluded.duration
        """, (
            student_id,
            session_id,
            date,
            entry_time,
            exit_time,
            duration
        ))

        conn.commit()

    finally:

        conn.close()


def get_attendance_records(session_id=None):

    conn = get_connection()

    try:

        query = """
            SELECT
                students.name,
                students.roll_no,
                attendance.session_id,
                attendance.date,
                attendance.entry_time,
                attendance.exit_time,
                attendance.duration,
                attendance.status

            FROM attendance

            JOIN students
            ON attendance.student_id =
               students.student_id
        """

        if session_id is not None:

            query += " WHERE attendance.session_id = ?"

            records = conn.execute(
                query, (session_id,)
            ).fetchall()

        else:

            records = conn.execute(query).fetchall()

        return records

    finally:

        conn.close()

def initialize_engagement_table():

    conn = get_connection()

    try:

        conn.execute("""
            CREATE TABLE IF NOT EXISTS engagement (
                engagement_id INTEGER
                    PRIMARY KEY AUTOINCREMENT,

                session_id TEXT NOT NULL,

                timestamp TEXT NOT NULL,

                observed_faces INTEGER,

                forward_ratio REAL,

                movement_ratio REAL,

                low_movement_ratio REAL
            )
        """)

        conn.commit()

    finally:
        conn.close()


def save_engagement(
    session_id,
    timestamp,
    observed_faces,
    forward_ratio,
    movement_ratio,
    low_movement_ratio
):

    conn = get_connection()

    try:

        conn.execute("""
            INSERT INTO engagement (
                session_id,
                timestamp,
                observed_faces,
                forward_ratio,
                movement_ratio,
                low_movement_ratio
            )
            VALUES (?, ?, ?, ?, ?, ?)
        """, (
            session_id,
            timestamp,
            observed_faces,
            forward_ratio,
            movement_ratio,
            low_movement_ratio
        ))

        conn.commit()

    finally:
        conn.close()


def get_engagement_records():

    conn = get_connection()

    try:

        return conn.execute("""
            SELECT *
            FROM engagement
            ORDER BY engagement_id DESC
        """).fetchall()

    finally:
        conn.close()

def initialize_audio_table():

    conn = get_connection()

    try:

        conn.execute("""
            CREATE TABLE IF NOT EXISTS audio_analytics (

                audio_id INTEGER
                    PRIMARY KEY AUTOINCREMENT,

                session_id TEXT NOT NULL,

                timestamp TEXT NOT NULL,

                rms_energy REAL,

                zero_crossing_rate REAL,

                silence_ratio REAL,

                activity_ratio REAL
            )
        """)

        # Check existing columns
        columns = {
            row[1]
            for row in conn.execute(
                "PRAGMA table_info(audio_analytics)"
            )
        }

        new_columns = {
            "speech_ratio": "REAL",
            "noise_ratio": "REAL",
            "sound_level_dbfs": "REAL",
            "ambient_noise_dbfs": "REAL",
            "amplitude_variation": "REAL"
        }

        # Upgrade old database without deleting data
        for column, datatype in new_columns.items():

            if column not in columns:

                conn.execute(
                    f"ALTER TABLE audio_analytics "
                    f"ADD COLUMN {column} {datatype}"
                )

        conn.commit()

    finally:

        conn.close()

def save_audio_analytics(
    session_id,
    timestamp,
    rms_energy,
    zero_crossing_rate,
    silence_ratio,
    activity_ratio,
    speech_ratio=None,
    noise_ratio=None,
    sound_level_dbfs=None,
    ambient_noise_dbfs=None,
    amplitude_variation=None
):

    conn = get_connection()

    try:

        conn.execute("""
            INSERT INTO audio_analytics (

                session_id,

                timestamp,

                rms_energy,

                zero_crossing_rate,

                silence_ratio,

                activity_ratio,

                speech_ratio,

                noise_ratio,

                sound_level_dbfs,

                ambient_noise_dbfs,

                amplitude_variation
            )

            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)

        """, (

            session_id,

            timestamp,

            rms_energy,

            zero_crossing_rate,

            silence_ratio,

            activity_ratio,

            speech_ratio,

            noise_ratio,

            sound_level_dbfs,

            ambient_noise_dbfs,

            amplitude_variation
        ))

        conn.commit()

    finally:

        conn.close()

def get_audio_records():

    conn = get_connection()

    try:

        return conn.execute("""
            SELECT *
            FROM audio_analytics
            ORDER BY audio_id DESC
        """).fetchall()

    finally:

        conn.close()

def initialize_fusion_table():

    conn = get_connection()

    try:

        conn.execute("""
            CREATE TABLE IF NOT EXISTS fusion_analytics (

                fusion_id INTEGER
                    PRIMARY KEY AUTOINCREMENT,

                session_id TEXT NOT NULL,

                timestamp TEXT NOT NULL,

                mode TEXT NOT NULL,

                present_count INTEGER,

                visual_id INTEGER,

                audio_id INTEGER,

                context_json TEXT NOT NULL,

                UNIQUE(session_id, visual_id),

                UNIQUE(session_id, audio_id)
            )
        """)

        conn.commit()

    finally:

        conn.close()


def get_session_signals(session_id):

    conn = get_connection()

    conn.row_factory = sqlite3.Row

    try:

        visual = conn.execute("""
            SELECT *
            FROM engagement
            WHERE session_id = ?
            ORDER BY timestamp, engagement_id
        """, (session_id,)).fetchall()

        audio = conn.execute("""
            SELECT *
            FROM audio_analytics
            WHERE session_id = ?
            ORDER BY timestamp, audio_id
        """, (session_id,)).fetchall()

        return (
            [dict(row) for row in visual],
            [dict(row) for row in audio]
        )

    finally:

        conn.close()


def save_fusion_record(
    session_id,
    timestamp,
    mode,
    present_count,
    visual_id,
    audio_id,
    context_json
):

    conn = get_connection()

    try:

        conn.execute("""
            INSERT INTO fusion_analytics (
                session_id,
                timestamp,
                mode,
                present_count,
                visual_id,
                audio_id,
                context_json
            )
            VALUES (?, ?, ?, ?, ?, ?, ?)
        """, (
            session_id,
            timestamp,
            mode,
            present_count,
            visual_id,
            audio_id,
            context_json
        ))

        conn.commit()

    finally:

        conn.close()


def get_fusion_records(session_id=None):

    conn = get_connection()

    conn.row_factory = sqlite3.Row

    try:

        if session_id is None:

            rows = conn.execute("""
                SELECT *
                FROM fusion_analytics
                ORDER BY fusion_id DESC
            """).fetchall()

        else:

            rows = conn.execute("""
                SELECT *
                FROM fusion_analytics
                WHERE session_id = ?
                ORDER BY fusion_id DESC
            """, (session_id,)).fetchall()

        return [dict(row) for row in rows]

    finally:

        conn.close()

def initialize_suggestions_table():

    conn = get_connection()

    try:

        conn.execute("""
            CREATE TABLE IF NOT EXISTS teaching_suggestions (

                suggestion_id INTEGER
                    PRIMARY KEY AUTOINCREMENT,

                session_id TEXT NOT NULL,

                timestamp TEXT NOT NULL,

                source TEXT NOT NULL,

                suggestion TEXT NOT NULL,

                context_json TEXT
            )
        """)

        conn.commit()

    finally:

        conn.close()


def save_teaching_suggestion(
    session_id,
    timestamp,
    source,
    suggestion,
    context_json
):

    conn = get_connection()

    try:

        conn.execute("""
            INSERT INTO teaching_suggestions (
                session_id,
                timestamp,
                source,
                suggestion,
                context_json
            )
            VALUES (?, ?, ?, ?, ?)
        """, (
            session_id,
            timestamp,
            source,
            suggestion,
            context_json
        ))

        conn.commit()

    finally:

        conn.close()


def get_teaching_suggestions(session_id=None):

    conn = get_connection()

    conn.row_factory = sqlite3.Row

    try:

        if session_id is None:

            rows = conn.execute("""
                SELECT *
                FROM teaching_suggestions
                ORDER BY suggestion_id DESC
            """).fetchall()

        else:

            rows = conn.execute("""
                SELECT *
                FROM teaching_suggestions
                WHERE session_id = ?
                ORDER BY suggestion_id DESC
            """, (session_id,)).fetchall()

        return [dict(row) for row in rows]

    finally:

        conn.close()

def initialize_student_metrics_table():

    conn = get_connection()

    try:

        conn.execute("""
            CREATE TABLE IF NOT EXISTS student_metrics (

                metric_id INTEGER
                    PRIMARY KEY AUTOINCREMENT,

                session_id TEXT NOT NULL,

                student_id INTEGER NOT NULL,

                window_id INTEGER NOT NULL,

                start_time REAL NOT NULL,

                end_time REAL NOT NULL,

                visible_seconds REAL NOT NULL,

                presence_ratio REAL,

                movement_ratio REAL,

                low_movement_ratio REAL,

                FOREIGN KEY (student_id)
                    REFERENCES students(student_id),

                UNIQUE (
                    session_id,
                    student_id,
                    window_id
                )
            )
        """)

        conn.commit()

    finally:

        conn.close()


def save_student_metrics(
    session_id,
    student_id,
    window_id,
    start_time,
    end_time,
    visible_seconds,
    presence_ratio,
    movement_ratio=None,
    low_movement_ratio=None
):

    conn = get_connection()

    try:

        conn.execute("""
            INSERT INTO student_metrics (

                session_id,
                student_id,
                window_id,
                start_time,
                end_time,
                visible_seconds,
                presence_ratio,
                movement_ratio,
                low_movement_ratio
            )

            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)

            ON CONFLICT(
                session_id,
                student_id,
                window_id
            )

            DO UPDATE SET

                end_time = excluded.end_time,

                visible_seconds =
                    excluded.visible_seconds,

                presence_ratio =
                    excluded.presence_ratio,

                movement_ratio =
                    excluded.movement_ratio,

                low_movement_ratio =
                    excluded.low_movement_ratio

        """, (

            session_id,
            student_id,
            window_id,
            start_time,
            end_time,
            visible_seconds,
            presence_ratio,
            movement_ratio,
            low_movement_ratio
        ))

        conn.commit()

    finally:

        conn.close()


def get_student_metrics(session_id, student_id):

    conn = get_connection()

    conn.row_factory = sqlite3.Row

    try:

        records = conn.execute("""
            SELECT *
            FROM student_metrics

            WHERE session_id = ?
            AND student_id = ?

            ORDER BY window_id ASC

        """, (session_id, student_id)).fetchall()

        return [dict(row) for row in records]

    finally:

        conn.close()

if __name__ == "__main__":

    initialize_database()