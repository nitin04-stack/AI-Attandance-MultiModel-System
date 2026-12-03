from database.db_manager import get_connection


def initialize_academic_tables():

    conn = get_connection()

    try:

        conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS subjects (

                subject_id INTEGER
                    PRIMARY KEY AUTOINCREMENT,

                subject_name TEXT NOT NULL,

                subject_code TEXT NOT NULL
                    COLLATE NOCASE,

                department TEXT NOT NULL,

                semester INTEGER NOT NULL
                    CHECK(semester BETWEEN 1 AND 8),

                teacher_id INTEGER NOT NULL,

                created_at TEXT NOT NULL
                    DEFAULT CURRENT_TIMESTAMP,

                UNIQUE(teacher_id, subject_code),

                FOREIGN KEY(teacher_id)
                    REFERENCES users(user_id)
            );


            CREATE TABLE IF NOT EXISTS classrooms (

                classroom_id INTEGER
                    PRIMARY KEY AUTOINCREMENT,

                classroom_name TEXT NOT NULL,

                department TEXT NOT NULL,

                semester INTEGER NOT NULL
                    CHECK(semester BETWEEN 1 AND 8),

                section TEXT NOT NULL,

                teacher_id INTEGER NOT NULL,

                created_at TEXT NOT NULL
                    DEFAULT CURRENT_TIMESTAMP,

                UNIQUE(
                    teacher_id,
                    classroom_name
                ),

                FOREIGN KEY(teacher_id)
                    REFERENCES users(user_id)
            );


            CREATE TABLE IF NOT EXISTS classroom_students (

                classroom_id INTEGER NOT NULL,

                student_id INTEGER NOT NULL,

                assigned_at TEXT NOT NULL
                    DEFAULT CURRENT_TIMESTAMP,

                PRIMARY KEY(
                    classroom_id,
                    student_id
                ),

                FOREIGN KEY(classroom_id)
                    REFERENCES classrooms(classroom_id)
                    ON DELETE CASCADE,

                FOREIGN KEY(student_id)
                    REFERENCES students(student_id)
                    ON DELETE CASCADE
            );


            CREATE TABLE IF NOT EXISTS classroom_subjects (

                classroom_id INTEGER NOT NULL,

                subject_id INTEGER NOT NULL,

                PRIMARY KEY(
                    classroom_id,
                    subject_id
                ),

                FOREIGN KEY(classroom_id)
                    REFERENCES classrooms(classroom_id)
                    ON DELETE CASCADE,

                FOREIGN KEY(subject_id)
                    REFERENCES subjects(subject_id)
                    ON DELETE CASCADE
            );
            """
        )

        conn.commit()

        print("Academic tables initialized successfully")

    finally:

        conn.close()