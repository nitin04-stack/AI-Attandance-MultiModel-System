import os
import sys
import uuid
import tempfile
import subprocess

from pathlib import Path
from threading import RLock

from database.db_manager import get_connection

from database.academic_session_manager import (
    create_academic_session,
    finish_academic_session
)


PROJECT_ROOT = Path(__file__).resolve().parents[1]


class SessionManager:

    def __init__(self):

        self.lock = RLock()

        self.process = None

        self.stop_file = None

        self.frame_file = None

        self.complete_file = None

        self.session = None

        self.stopping = False

        self.last_session = None


    # ======================================
    # READ ACADEMIC SESSION STATUS
    # ======================================

    def _read_session(self):

        if self.session is None:
            return None

        conn = get_connection()

        try:

            row = conn.execute(
                """
                SELECT engine_session_id, status
                FROM academic_sessions
                WHERE academic_session_id = ?
                """,
                (self.session["academic_session_id"],)
            ).fetchone()

            if row:

                self.session["engine_session_id"] = row[0]

                self.session["status"] = row[1]

            return self.session

        finally:

            conn.close()


    # ======================================
    # CLEAN TEMPORARY FILES
    # ======================================

    def _cleanup_files(self):

        paths = [
            self.stop_file,
            self.frame_file,
            self.complete_file
        ]

        if self.frame_file:

            paths.append(
                Path(str(self.frame_file) + ".tmp")
            )

        for path in paths:

            if path is not None:

                try:

                    path.unlink(missing_ok=True)

                except OSError:

                    pass

        self.stop_file = None

        self.frame_file = None

        self.complete_file = None


    # ======================================
    # CHECK PROCESS COMPLETION
    # ======================================

    def _refresh_process(self):

        if self.process is None:
            return

        return_code = self.process.poll()

        if return_code is None:
            return

        session = self._read_session()

        completed = bool(

            return_code == 0

            and self.complete_file is not None

            and self.complete_file.exists()

            and session

            and session.get("engine_session_id")
        )

        if session:

            finish_academic_session(

                session["academic_session_id"],

                failed=not completed
            )

            self.last_session = {

                **session,

                "status": (

                    "pending_review"

                    if completed

                    else "failed"
                )
            }

        self._cleanup_files()

        self.process = None

        self.session = None

        self.stopping = False


    # ======================================
    # START ACADEMIC SESSION
    # ======================================

    def start_session(
        self,
        classroom_id,
        subject_id,
        teacher_id
    ):

        with self.lock:

            self._refresh_process()

            if self.process is not None:

                raise RuntimeError(
                    "A classroom session is already running"
                )

            self.session = create_academic_session(

                classroom_id=classroom_id,

                subject_id=subject_id,

                teacher_id=teacher_id
            )

            session_token = uuid.uuid4().hex

            temp_folder = Path(tempfile.gettempdir())

            self.stop_file = temp_folder / (
                f"attendance_stop_{session_token}.flag"
            )

            self.frame_file = temp_folder / (
                f"attendance_frame_{session_token}.jpg"
            )

            self.complete_file = temp_folder / (
                f"attendance_complete_{session_token}.flag"
            )

            env = os.environ.copy()

            env["ATTENDANCE_STOP_FILE"] = str(
                self.stop_file
            )

            env["ATTENDANCE_FRAME_FILE"] = str(
                self.frame_file
            )

            env["ATTENDANCE_COMPLETE_FILE"] = str(
                self.complete_file
            )

            env["ACADEMIC_SESSION_ID"] = (
                self.session["academic_session_id"]
            )

            self.stopping = False

            self.last_session = None

            try:

                self.process = subprocess.Popen(

                    [
                        sys.executable,
                        "-u",
                        "main.py"
                    ],

                    cwd=str(PROJECT_ROOT),

                    env=env
                )

            except Exception:

                finish_academic_session(

                    self.session["academic_session_id"],

                    failed=True
                )

                self._cleanup_files()

                self.process = None

                self.session = None

                raise

            return self.get_status(teacher_id)


    # ======================================
    # STOP SESSION
    # ======================================

    def stop_session(self, teacher_id=None):

        with self.lock:

            self._refresh_process()

            if self.process is None:

                return self.get_status(teacher_id)

            if (

                teacher_id is not None

                and self.session

                and self.session["teacher_id"]
                    != teacher_id

            ):

                raise PermissionError(
                    "This session belongs to another teacher"
                )

            if self.stop_file:

                self.stop_file.touch()

                self.stopping = True

            return self.get_status(teacher_id)


    # ======================================
    # GET CAMERA FRAME PATH
    # ======================================

    def get_frame_path(self):

        with self.lock:

            self._refresh_process()

            if (
                self.process is None
                or self.stopping
            ):

                return None

            return self.frame_file


    # ======================================
    # GET SESSION STATUS
    # ======================================

    def get_status(self, teacher_id=None):

        with self.lock:

            self._refresh_process()

            running = self.process is not None

            session = self._read_session()

            last_session = self.last_session

            if teacher_id is not None:

                if (
                    session
                    and session["teacher_id"] != teacher_id
                ):

                    session = None

                if (
                    last_session
                    and last_session["teacher_id"] != teacher_id
                ):

                    last_session = None

            ready = bool(

                session

                and session.get("engine_session_id")

                and self.frame_file

                and self.frame_file.exists()

                and not self.stopping
            )

            return {

                "running": running,

                "stopping": self.stopping,

                "ready": ready,

                "pid": (

                    self.process.pid

                    if running

                    else None
                ),

                "session": session,

                "last_session": last_session,

                "owned_by_other_teacher": bool(

                    running

                    and teacher_id is not None

                    and session is None
                )
            }


session_manager = SessionManager()