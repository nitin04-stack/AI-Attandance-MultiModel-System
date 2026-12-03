from fastapi import (
    APIRouter,
    Depends,
    HTTPException
)

from pydantic import BaseModel, Field

from typing import Optional

from ai_assistant.llm_client import (

    check_model_status,

    LLMUnavailableError,

    LLMBusyError
)

from ai_assistant.teaching_assistant import (
    ask_teaching_assistant
)

from backend.routes.authentication import (
    require_teacher
)


router = APIRouter(

    prefix="/teaching",

    tags=["AI Teaching Assistant"],

    dependencies=[Depends(require_teacher)]
)


# ==========================================
# REQUEST SCHEMA
# ==========================================

class TeachingQuestion(BaseModel):

    question: str = Field(

        min_length=1,

        max_length=1500
    )

    session_id: Optional[str] = Field(

        default=None,

        max_length=200
    )


# ==========================================
# AI MODEL STATUS
# ==========================================

@router.get("/status")
def teaching_status():

    return check_model_status()


# ==========================================
# TEACHER CHAT
# ==========================================

@router.post("/ask")
def ask_question(data: TeachingQuestion):

    try:

        return ask_teaching_assistant(

            question=data.question,

            session_id=data.session_id
        )

    except ValueError as error:

        raise HTTPException(

            status_code=400,

            detail=str(error)
        )

    except LLMBusyError as error:

        raise HTTPException(

            status_code=429,

            detail=str(error)
        )

    except LLMUnavailableError as error:

        raise HTTPException(

            status_code=503,

            detail=str(error)
        )