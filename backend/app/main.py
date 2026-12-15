import os
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from .config import SNAPSHOTS
from .routes import camera, history, images, system, videos, alerts
from .services import db


@asynccontextmanager
async def lifespan(_: FastAPI):
    db.init()
    yield


app = FastAPI(
    title="PPE Detection API",
    version="2.1.0",
    lifespan=lifespan,
)

origins = os.getenv(
    "PPE_CORS_ORIGINS",
    "http://localhost:5173,http://127.0.0.1:5173",
).split(",")

app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_methods=["*"],
    allow_headers=["*"],
)
app.include_router(alerts.router)
app.include_router(system.router)
app.include_router(videos.router)
app.include_router(camera.router)
app.include_router(images.router)
app.include_router(history.router)

app.mount(
    "/api/snapshots",
    StaticFiles(directory=SNAPSHOTS),
    name="snapshots",
)


@app.get("/")
def root():
    return {
        "api": "working",
        "docs": "/docs",
    }