from backend.origin_config import get_allowed_origins
from contextlib import asynccontextmanager

from fastapi import FastAPI, Depends
from fastapi.middleware.cors import CORSMiddleware

from backend.session_manager import session_manager

from database.db_manager import (
    initialize_database,
    initialize_fusion_table,
    initialize_student_metrics_table
)

from auth.user_manager import initialize_users_table
from auth.invitation_manager import initialize_invitations_table

from database.academic_manager import (
    initialize_academic_tables
)

from database.academic_session_manager import (
    initialize_academic_session_tables
)

from database.attendance_correction import (
    initialize_attendance_audit
)

from database.privacy_manager import (
    initialize_privacy_tables
)

from backend.routes.authentication import (
    router as auth_router,
    require_teacher
)

from backend.routes.attendance import router as attendance_router
from backend.routes.analytics import router as analytics_router
from backend.routes.realtime import router as realtime_router
from backend.routes.session import router as session_router
from backend.routes.camera import router as camera_router
from backend.routes.students import router as students_router
from backend.routes.enrollment import router as enrollment_router
from backend.routes.signup import router as signup_router
from backend.routes.invitations import router as invitations_router
from backend.routes.student_portal import router as student_portal_router
from backend.routes.student_analytics import router as student_analytics_router
from backend.routes.teaching import router as teaching_router
from backend.routes.academic import router as academic_router
from backend.routes.attendance_review import router as attendance_review_router
from backend.routes.verified_attendance import router as verified_attendance_router
from backend.routes.reports import router as reports_router
from backend.routes.academic_edit import router as academic_edit_router
from backend.routes.attendance_correction import router as attendance_correction_router


# ==========================================
# APPLICATION LIFESPAN
# ==========================================

@asynccontextmanager
async def lifespan(app: FastAPI):

    initialize_database()

    initialize_users_table()

    initialize_academic_tables()

    initialize_academic_session_tables()

    initialize_attendance_audit()

    initialize_privacy_tables()

    initialize_invitations_table()

    initialize_fusion_table()

    initialize_student_metrics_table()

    print("=" * 55)
    print("Multimodel Attandance System")
    print("=" * 55)

    print("Database initialized")
    print("Authentication API ready")
    print("Attendance API ready")
    print("Analytics API ready")
    print("Academic API ready")
    print("Reports API ready")
    print("WebSocket API ready")

    try:

        yield

    finally:

        session_manager.stop_session()

        print("Backend server stopped")


# ==========================================
# FASTAPI APPLICATION
# ==========================================

app = FastAPI(

    title="Multimodel Attandance System",

    description=(
        "Multimodal AI Attendance "
        "and Classroom Analytics"
    ),

    version="2.0.0",

    lifespan=lifespan
)


# ==========================================
# CORS CONFIGURATION
# ==========================================

app.add_middleware(

    CORSMiddleware,

    allow_origins=list(get_allowed_origins()),

    allow_credentials=False,

    allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],

    allow_headers=["*"]
)


# ==========================================
# TEACHER PROTECTED ROUTERS
# ==========================================

protected_routers = [

    attendance_router,

    analytics_router,

    session_router,

    camera_router,

    students_router,

    enrollment_router
]


for router in protected_routers:

    app.include_router(

        router,

        dependencies=[
            Depends(require_teacher)
        ]
    )


# ==========================================
# INTERNALLY PROTECTED ROUTERS
# ==========================================

internal_routers = [

    auth_router,

    signup_router,

    realtime_router,

    invitations_router,

    student_portal_router,

    student_analytics_router,

    teaching_router,

    academic_router,

    attendance_review_router,

    verified_attendance_router,

    reports_router,

    academic_edit_router,

    attendance_correction_router
]


for router in internal_routers:

    app.include_router(router)


# ==========================================
# ROOT ENDPOINT
# ==========================================

@app.get("/")
def home():

    return {

        "project":
            "Multimodel Attandance System",

        "version": "2.0.0",

        "status": "running",

        "technology": {

            "face_detection":
                "MediaPipe BlazeFace",

            "face_recognition":
                "DeepFace VGG-Face",

            "face_tracking":
                "Centroid Tracking",

            "head_pose":
                "MediaPipe Face Landmarker",

            "audio_processing":
                "Librosa and WebRTC VAD",

            "fusion":
                "Timestamp Synchronization",

            "scoring":
                "Rule-based Activity Index",

            "database":
                "SQLite",

            "backend":
                "FastAPI",

            "communication":
                "REST API and WebSocket"
        }
    }


# ==========================================
# HEALTH CHECK
# ==========================================

@app.get("/health")
def health_check():

    return {

        "status": "healthy",

        "service": "Backend API",

        "websocket": "/ws/analytics"
    }