import os

from typing import Literal, Optional

from fastapi import APIRouter, HTTPException

from pydantic import BaseModel, Field

from auth.invitation_manager import (
    signup_with_invitation
)

from auth.security import create_access_token


router = APIRouter(
    prefix="/auth",
    tags=["Account Registration"]
)


class SignupRequest(BaseModel):

    full_name: str = Field(
        min_length=2,
        max_length=100
    )

    username: str = Field(
        min_length=3,
        max_length=100
    )

    password: str = Field(
        min_length=10,
        max_length=128
    )

    role: Literal["teacher", "student"]

    reference_id: str = Field(
        min_length=1,
        max_length=100
    )

    invitation_code: Optional[str] = Field(
        default=None,
        max_length=128
    )


@router.post("/signup", status_code=201)
def signup(data: SignupRequest):

    invitation_code = (
        data.invitation_code or ""
    ).strip()


    # Student invitation is required

    if data.role == "student":

        if not invitation_code:

            raise HTTPException(
                status_code=400,
                detail="Student invitation code is required"
            )


    # Teacher signup for local development

    if data.role == "teacher":

        if os.getenv(
            "ALLOW_OPEN_TEACHER_SIGNUP"
        ) != "true":

            raise HTTPException(
                status_code=403,
                detail="Teacher registration is disabled"
            )


    try:

        user = signup_with_invitation(

            full_name=data.full_name.strip(),

            username=data.username.strip(),

            password=data.password,

            role=data.role,

            reference_id=data.reference_id.strip(),

            invitation_code=invitation_code
        )

    except ValueError as error:

        raise HTTPException(
            status_code=400,
            detail=str(error)
        )


    token = create_access_token(
        user["user_id"]
    )


    return {

        "message": "Account created successfully",

        "access_token": token,

        "token_type": "bearer",

        "user": user
    }