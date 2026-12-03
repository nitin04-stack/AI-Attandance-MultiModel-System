import sqlite3

from datetime import datetime, timezone

from database.db_manager import get_connection

from auth.security import (
    hash_password,
    verify_password
)


# ==========================================
# Initialize Users Table
# ==========================================

def initialize_users_table():

    conn = get_connection()

    try:

        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS users (

                user_id INTEGER PRIMARY KEY AUTOINCREMENT,

                username TEXT NOT NULL
                    COLLATE NOCASE UNIQUE,

                password_hash TEXT NOT NULL,

                full_name TEXT NOT NULL,

                role TEXT NOT NULL
                    CHECK(role IN ('teacher', 'student')),

                student_id INTEGER UNIQUE,

                is_active INTEGER NOT NULL DEFAULT 1,

                created_at TEXT NOT NULL,

                FOREIGN KEY(student_id)
                    REFERENCES students(student_id),

                CHECK (
                    (role = 'teacher' AND student_id IS NULL)
                    OR
                    (role = 'student' AND student_id IS NOT NULL)
                )
            )
            """
        )

        conn.commit()

        print("Users table initialized successfully")

    finally:

        conn.close()


# ==========================================
# Create User
# ==========================================

def create_user(
    username,
    password,
    full_name,
    role,
    student_id=None
):

    username = username.strip().lower()

    full_name = full_name.strip()

    if not username or not full_name:

        raise ValueError(
            "Username and full name are required"
        )

    if not 10 <= len(password) <= 128:

        raise ValueError(
            "Password must contain 10 to 128 characters"
        )

    if role not in ("teacher", "student"):

        raise ValueError("Invalid user role")

    if role == "student" and student_id is None:

        raise ValueError("Student ID is required")

    if role == "teacher" and student_id is not None:

        raise ValueError("Invalid teacher account")

    secured_password = hash_password(password)

    conn = get_connection()

    try:

        if student_id is not None:

            student = conn.execute(
                """
                SELECT student_id
                FROM students
                WHERE student_id = ?
                """,
                (student_id,)
            ).fetchone()

            if not student:

                raise ValueError("Student not found")

        cursor = conn.execute(
            """
            INSERT INTO users (

                username,
                password_hash,
                full_name,
                role,
                student_id,
                created_at

            )

            VALUES (?, ?, ?, ?, ?, ?)
            """,

            (
                username,

                secured_password,

                full_name,

                role,

                student_id,

                datetime.now(timezone.utc).isoformat()
            )
        )

        conn.commit()

        return cursor.lastrowid

    except sqlite3.IntegrityError:

        conn.rollback()

        raise ValueError(
            "Username or student account already exists"
        )

    finally:

        conn.close()


# ==========================================
# Get User By Username
# ==========================================

def get_user_by_username(username):

    conn = get_connection()

    conn.row_factory = sqlite3.Row

    try:

        user = conn.execute(
            """
            SELECT *
            FROM users
            WHERE username = ?
            """,

            (username.strip().lower(),)
        ).fetchone()

        return dict(user) if user else None

    finally:

        conn.close()


# ==========================================
# Get User By ID
# ==========================================

def get_user_by_id(user_id):

    conn = get_connection()

    conn.row_factory = sqlite3.Row

    try:

        user = conn.execute(
            """
            SELECT
                user_id,
                username,
                full_name,
                role,
                student_id,
                is_active
            FROM users
            WHERE user_id = ?
            """,

            (user_id,)
        ).fetchone()

        return dict(user) if user else None

    finally:

        conn.close()


# ==========================================
# Authenticate User
# ==========================================

# Used when username does not exist,
# to reduce password verification timing differences.

DUMMY_HASH = hash_password(
    "dummy-password-not-for-login"
)


def authenticate_user(username, password):

    user = get_user_by_username(username)

    stored_hash = (
        user["password_hash"]
        if user
        else DUMMY_HASH
    )

    valid_password = verify_password(
        password,
        stored_hash
    )

    if not user or not valid_password:

        return None

    if not user["is_active"]:

        return None

    user.pop("password_hash", None)

    return user