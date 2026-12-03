import hashlib
import secrets
import sqlite3

from datetime import datetime, timedelta, timezone

from database.db_manager import get_connection

from auth.security import hash_password


def hash_invitation(code):

    return hashlib.sha256(
        code.strip().encode("utf-8")
    ).hexdigest()


# ==========================================
# INITIALIZE INVITATION TABLE
# ==========================================

def initialize_invitations_table():

    conn = get_connection()

    try:

        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS invitations (

                invitation_id INTEGER
                    PRIMARY KEY AUTOINCREMENT,

                code_hash TEXT NOT NULL UNIQUE,

                role TEXT NOT NULL
                    CHECK(role IN ('teacher', 'student')),

                reference_id TEXT NOT NULL,

                expires_at TEXT NOT NULL,

                used INTEGER NOT NULL DEFAULT 0,

                created_at TEXT NOT NULL
            )
            """
        )

        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS teacher_identities (

                employee_id TEXT PRIMARY KEY,

                user_id INTEGER NOT NULL UNIQUE,

                FOREIGN KEY(user_id)
                    REFERENCES users(user_id)
            )
            """
        )

        conn.commit()

        print("Invitation tables initialized")

    finally:

        conn.close()


# ==========================================
# GENERATE INVITATION
# ==========================================

def create_invitation(role, reference_id):

    role = role.strip().lower()

    reference_id = reference_id.strip().upper()

    if role not in ("teacher", "student"):

        raise ValueError("Invalid role")

    if not reference_id:

        raise ValueError("Reference ID is required")

    code = secrets.token_urlsafe(24)

    now = datetime.now(timezone.utc)

    expires_at = now + timedelta(hours=24)

    conn = get_connection()

    try:

        conn.execute("BEGIN IMMEDIATE")

        if role == "student":

            student = conn.execute(
                """
                SELECT student_id
                FROM students
                WHERE UPPER(roll_no) = ?
                """,
                (reference_id,)
            ).fetchone()

            if not student:

                raise ValueError(
                    "Student must be registered first"
                )

            account = conn.execute(
                """
                SELECT user_id FROM users
                WHERE student_id = ?
                """,
                (student[0],)
            ).fetchone()

            if account:

                raise ValueError(
                    "Student account already exists"
                )

        else:

            account = conn.execute(
                """
                SELECT user_id
                FROM teacher_identities
                WHERE employee_id = ?
                """,
                (reference_id,)
            ).fetchone()

            if account:

                raise ValueError(
                    "Teacher account already exists"
                )

        # Invalidate older unused invitations

        conn.execute(
            """
            UPDATE invitations
            SET used = 1
            WHERE role = ?
              AND reference_id = ?
              AND used = 0
            """,
            (role, reference_id)
        )

        conn.execute(
            """
            INSERT INTO invitations (
                code_hash,
                role,
                reference_id,
                expires_at,
                created_at
            )
            VALUES (?, ?, ?, ?, ?)
            """,
            (
                hash_invitation(code),
                role,
                reference_id,
                expires_at.isoformat(),
                now.isoformat()
            )
        )

        conn.commit()

        return code

    except Exception:

        conn.rollback()

        raise

    finally:

        conn.close()


# ==========================================
# REGISTER ACCOUNT USING INVITATION
# ==========================================

def signup_with_invitation(
    full_name,
    username,
    password,
    role,
    reference_id,
    invitation_code=""
):

    full_name = full_name.strip()

    username = username.strip().lower()

    reference_id = reference_id.strip().upper()

    if role not in ("student", "teacher"):

        raise ValueError("Invalid role")

    if not full_name or not username or not reference_id:

        raise ValueError("All fields are required")

    if not 10 <= len(password) <= 128:

        raise ValueError(
            "Password must contain 10 to 128 characters"
        )

    if role == "student" and not invitation_code.strip():

        raise ValueError(
            "Student invitation code is required"
        )

    secured_password = hash_password(password)

    conn = get_connection()

    conn.row_factory = sqlite3.Row

    try:

        conn.execute("BEGIN IMMEDIATE")

        now = datetime.now(timezone.utc)

        student_id = None

        invitation = None


        # ======================================
        # STUDENT SIGNUP
        # ======================================

        if role == "student":

            invitation = conn.execute(
                """
                SELECT *
                FROM invitations
                WHERE code_hash = ?
                """,
                (hash_invitation(invitation_code),)
            ).fetchone()

            if (
                not invitation
                or invitation["used"]
                or invitation["role"] != "student"
                or invitation["reference_id"] != reference_id
                or datetime.fromisoformat(
                    invitation["expires_at"]
                ) <= now
            ):

                raise ValueError(
                    "Invalid, expired or already used invitation"
                )

            student = conn.execute(
                """
                SELECT student_id, name
                FROM students
                WHERE UPPER(roll_no) = ?
                """,
                (reference_id,)
            ).fetchone()

            if not student:

                raise ValueError(
                    "Student not registered"
                )

            student_id = student["student_id"]

            full_name = student["name"]


        # ======================================
        # TEACHER SIGNUP
        # NO INVITATION REQUIRED
        # ======================================

        else:

            existing_teacher = conn.execute(
                """
                SELECT user_id
                FROM teacher_identities
                WHERE employee_id = ?
                """,
                (reference_id,)
            ).fetchone()

            if existing_teacher:

                raise ValueError(
                    "Employee ID already registered"
                )


        # ======================================
        # CREATE USER ACCOUNT
        # ======================================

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
                now.isoformat()
            )
        )

        user_id = cursor.lastrowid


        # SAVE TEACHER EMPLOYEE ID

        if role == "teacher":

            conn.execute(
                """
                INSERT INTO teacher_identities (
                    employee_id,
                    user_id
                )
                VALUES (?, ?)
                """,
                (reference_id, user_id)
            )


        # CONSUME STUDENT INVITATION

        if role == "student":

            conn.execute(
                """
                UPDATE invitations
                SET used = 1
                WHERE invitation_id = ?
                """,
                (invitation["invitation_id"],)
            )

        conn.commit()

        return {
            "user_id": user_id,
            "username": username,
            "full_name": full_name,
            "role": role,
            "student_id": student_id
        }

    except sqlite3.IntegrityError:

        conn.rollback()

        raise ValueError(
            "Username or linked account already exists"
        )

    except Exception:

        conn.rollback()

        raise

    finally:

        conn.close()