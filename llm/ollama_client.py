import requests

from config import (
    OLLAMA_URL,
    OLLAMA_MODEL,
    LLM_TIMEOUT,
    LLM_TEMPERATURE
)


class OllamaClient:

    def __init__(self):

        self.url = OLLAMA_URL
        self.model = OLLAMA_MODEL


    def generate(self, system_prompt, user_prompt):

        payload = {

            "model": self.model,

            "stream": False,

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

            "options": {
                "temperature": LLM_TEMPERATURE,
                "num_predict": 250,
                "num_ctx": 4096
            }
        }

        try:

            response = requests.post(
                self.url,
                json=payload,
                timeout=LLM_TIMEOUT
            )

            response.raise_for_status()

            result = response.json()

            return result["message"]["content"].strip()

        except (
            requests.RequestException,
            ValueError,
            KeyError,
            TypeError
        ) as error:

            print(f"Ollama Error: {error}")

            return None