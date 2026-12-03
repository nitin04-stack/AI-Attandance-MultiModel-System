from fastapi import (
    APIRouter,
    HTTPException,
    Depends
)

from fastapi.security import (
    HTTPBearer,
    HTTPAuthorizationCredentials
)

from pydantic import BaseModel, Field

from auth.user_manager import (
    authenticate_user,
    get_user_by_id
)

from auth.security import (
    create_access_token,
    decode_access_token
)


router = APIRouter(

    prefix="/auth",

    tags=["Authentication"]
)


bearer_scheme = HTTPBearer(
    auto_error=False
)


class LoginRequest(BaseModel):

    username: str = Field(
        min_length=1,
        max_length=100
    )

    password: str = Field(
        min_length=1,
        max_length=128
    )


def unauthorized():

    return HTTPException(

        status_code=401,

        detail="Invalid or expired authentication",

        headers={
            "WWW-Authenticate": "Bearer"
        }
    )


# ==========================================
# Get Current Authenticated User
# ==========================================

def get_current_user(

    credentials: HTTPAuthorizationCredentials = Depends(
        bearer_scheme
    )

):

    if credentials is None:

        raise unauthorized()

    payload = decode_access_token(
        credentials.credentials
    )

    if payload is None:

        raise unauthorized()

    try:

        user_id = int(payload["sub"])

    except (KeyError, ValueError, TypeError):

        raise unauthorized()

    user = get_user_by_id(user_id)

    if not user or not user["is_active"]:

        raise unauthorized()

    return user


# ==========================================
# Teacher Permission
# ==========================================

def require_teacher(
    user: dict = Depends(get_current_user)
):

    if user["role"] != "teacher":

        raise HTTPException(

            status_code=403,

            detail="Teacher access required"
        )

    return user


# ==========================================
# Student Permission
# ==========================================

def require_student(
    user: dict = Depends(get_current_user)
):

    if user["role"] != "student":

        raise HTTPException(

            status_code=403,

            detail="Student access required"
        )

    return user


# ==========================================
# Login
# ==========================================

@router.post("/login")
def login(data: LoginRequest):

    user = authenticate_user(

        data.username,

        data.password
    )

    if not user:

        raise HTTPException(

            status_code=401,

            detail="Invalid username or password",

            headers={
                "WWW-Authenticate": "Bearer"
            }
        )

    token = create_access_token(
        user["user_id"]
    )

    return {

        "access_token": token,

        "token_type": "bearer",

        "user": {

            "user_id": user["user_id"],

            "username": user["username"],

            "full_name": user["full_name"],

            "role": user["role"],

            "student_id": user["student_id"]
        }
    }


# ==========================================
# Current User Profile
# ==========================================

@router.get("/me")
def current_profile(

    user: dict = Depends(get_current_user)

):

    return user


# ==========================================
# Teacher Access Test
# ==========================================

@router.get("/teacher-test")
def teacher_test(

    user: dict = Depends(require_teacher)

):

    return {

        "message": "Teacher access granted",

        "username": user["username"]
    }