from fastapi import WebSocket


class WebSocketManager:

    def __init__(self):

        self.active_connections = set()


    async def connect(self, websocket: WebSocket):

        await websocket.accept()

        self.active_connections.add(
            websocket
        )

        print("Dashboard connected")

        print(
            "Active connections:",
            len(self.active_connections)
        )


    def disconnect(self, websocket: WebSocket):

        self.active_connections.discard(
            websocket
        )

        print("Dashboard disconnected")


    async def send_data(
        self, websocket: WebSocket, data: dict
    ):

        await websocket.send_json(data)


manager = WebSocketManager()