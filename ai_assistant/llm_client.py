import os

import requests

from pathlib import Path

from dotenv import load_dotenv

from threading import Lock


PROJECT_ROOT = Path(__file__).resolve().parents[1]

load_dotenv(PROJECT_ROOT / ".env")


OLLAMA_URL = os.getenv(
    "OLLAMA_URL",
    "http://127.0.0.1:11434"
).rstrip("/")


OLLAMA_MODEL = os.getenv(
    "OLLAMA_MODEL",
    "qwen2.5:1.5b"
)


OLLAMA_TIMEOUT = int(
    os.getenv("OLLAMA_TIMEOUT", "120")
)


generation_lock = Lock()


class LLMUnavailableError(Exception):
    pass


class LLMBusyError(Exception):
    pass


# ==========================================
# CHECK MODEL STATUS
# ==========================================

def check_model_status():

    try:

        response = requests.get(

            f"{OLLAMA_URL}/api/tags",

            timeout=5
        )

        response.raise_for_status()

        models = response.json().get(
            "models",
            []
        )

        installed_models = [

            model.get("name")

            for model in models
        ]

        return {

            "ollama_running": True,

            "model": OLLAMA_MODEL,

            "model_available":
                OLLAMA_MODEL in installed_models
        }

    except (
        requests.RequestException,
        ValueError
    ):

        return {

            "ollama_running": False,

            "model": OLLAMA_MODEL,

            "model_available": False
        }


# ==========================================
# GENERATE AI RESPONSE
# ==========================================

def generate_response(
    system_prompt,
    user_prompt
):

    if not generation_lock.acquire(
        blocking=False
    ):

        raise LLMBusyError(
            "AI assistant is processing another request."
        )

    try:

        payload = {

            "model": OLLAMA_MODEL,

            "messages": [

                {
                    "role": "system",
                    "content": system_prompt
                },

                {
                    "role": "user",
                    "content": user_prompt
                }
            ],

            "stream": False,

            "options": {

                "temperature": 0.2,

                "num_predict": 500,

                "num_ctx": 4096
            },

            "keep_alive": "2m"
        }


        response = requests.post(

            f"{OLLAMA_URL}/api/chat",

            json=payload,

            timeout=(5, OLLAMA_TIMEOUT)
        )

        response.raise_for_status()

        data = response.json()

        answer = data.get(
            "message", {}
        ).get(
            "content", ""
        ).strip()

        if not answer:

            raise LLMUnavailableError(
                "AI model returned an empty response."
            )

        return answer


    except requests.Timeout:

        raise LLMUnavailableError(
            "AI response timed out. Try a shorter question."
        )


    except requests.RequestException:

        raise LLMUnavailableError(
            "Unable to communicate with Ollama. "
            "Check whether Ollama is running "
            "and the model is installed."
        )


    except ValueError:

        raise LLMUnavailableError(
            "Invalid response received from AI model."
        )


    finally:

        generation_lock.release()