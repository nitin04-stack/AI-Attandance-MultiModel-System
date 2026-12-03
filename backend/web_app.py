from pathlib import Path

from contextlib import asynccontextmanager

from fastapi import FastAPI

from fastapi.staticfiles import StaticFiles

from backend.app import app as api_app


ROOT = Path(__file__).resolve().parent.parent

DIST = ROOT / "frontend" / "dist"


if not (DIST / "index.html").is_file():

    raise RuntimeError(
        "Frontend build missing. "
        "Run npm run build inside frontend."
    )


@asynccontextmanager
async def lifespan(app):

    async with api_app.router.lifespan_context(
        api_app
    ):

        yield


app = FastAPI(

    title="Multimodel Attandance System",

    lifespan=lifespan,

    docs_url=None,

    redoc_url=None,

    openapi_url=None
)


# Backend routes remain unchanged.
# Browser accesses them through /api.

app.mount("/api", api_app)


# React production website.

app.mount(

    "/",

    StaticFiles(
        directory=str(DIST),
        html=True
    ),

    name="frontend"
)
