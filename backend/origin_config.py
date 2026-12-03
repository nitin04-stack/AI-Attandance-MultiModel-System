import os


def get_allowed_origins():

    origins = {
        "http://127.0.0.1:5173",
        "http://localhost:5173",
        "http://127.0.0.1:8000",
        "http://localhost:8000"
    }

    configured = os.getenv(
        "APP_ALLOWED_ORIGINS",
        ""
    )

    for origin in configured.split(","):

        origin = origin.strip().rstrip("/")

        if origin.startswith(
            ("https://", "http://")
        ) and "*" not in origin:

            origins.add(origin)

    return origins
