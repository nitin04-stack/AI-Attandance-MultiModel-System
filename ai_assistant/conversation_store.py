import time

from collections import deque
from threading import RLock


class ConversationStore:

    def __init__(

        self,

        max_messages=8,

        max_conversations=100,

        ttl_seconds=1800
    ):

        self.max_messages = max_messages

        self.max_conversations = max_conversations

        self.ttl_seconds = ttl_seconds

        self.conversations = {}

        self.lock = RLock()


    def _cleanup(self):

        now = time.monotonic()

        expired = [

            key

            for key, value
            in self.conversations.items()

            if now - value["updated_at"]
                > self.ttl_seconds
        ]

        for key in expired:

            self.conversations.pop(key, None)


    def get_history(self, teacher_id, session_id):

        key = (

            int(teacher_id),

            str(session_id or "general")
        )

        with self.lock:

            self._cleanup()

            conversation = self.conversations.get(key)

            if conversation is None:

                return []

            return [

                dict(message)

                for message in conversation["messages"]
            ]


    def add_exchange(
        self,
        teacher_id,
        session_id,
        question,
        answer
    ):

        key = (

            int(teacher_id),

            str(session_id or "general")
        )

        with self.lock:

            self._cleanup()

            if key not in self.conversations:

                if len(self.conversations) >= self.max_conversations:

                    oldest = min(

                        self.conversations,

                        key=lambda item:

                            self.conversations[item]["updated_at"]
                    )

                    self.conversations.pop(oldest, None)

                self.conversations[key] = {

                    "messages": deque(
                        maxlen=self.max_messages
                    ),

                    "updated_at": time.monotonic()
                }

            conversation = self.conversations[key]

            conversation["messages"].append({

                "role": "user",

                "content": str(question)[:1500]
            })

            conversation["messages"].append({

                "role": "assistant",

                "content": str(answer)[:2500]
            })

            conversation["updated_at"] = time.monotonic()


    def clear(self, teacher_id, session_id=None):

        with self.lock:

            key = (

                int(teacher_id),

                str(session_id or "general")
            )

            self.conversations.pop(key, None)


conversation_store = ConversationStore()