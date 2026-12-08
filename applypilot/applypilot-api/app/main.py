import asyncio
import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from . import config
from .db import init_db, session
from .routers import auth, autofill, jobs, profile, resumes, tailor, tracker

log = logging.getLogger("applypilot")


async def _auto_refresh():
    """Every JOB_REFRESH_HOURS, look for new jobs for everyone who saved search preferences."""
    interval = config.JOB_REFRESH_HOURS * 3600
    while True:
        await asyncio.sleep(interval)
        try:
            await asyncio.to_thread(_refresh_everyone)
        except Exception:
            log.exception("automatic job refresh failed")


def _refresh_everyone():
    with session() as db:
        ids = [r["user_id"] for r in db.execute("SELECT user_id FROM preferences").fetchall()]
    for uid in ids:
        with session() as db:
            prefs = jobs.read_prefs(db, uid)
            if prefs["keywords"].strip() or prefs["job_type"] != "any":
                jobs.refresh_for_user(db, uid)


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    task = asyncio.create_task(_auto_refresh()) if config.JOB_REFRESH_HOURS > 0 else None
    yield
    if task:
        task.cancel()


app = FastAPI(title="ApplyPilot API", version="1.0.0", lifespan=lifespan)
app.add_middleware(
    CORSMiddleware,
    allow_origins=config.CORS_ORIGINS,
    allow_origin_regex=r"^chrome-extension://[a-z]{32}$",  # the ApplyPilot browser extension
    allow_methods=["*"],
    allow_headers=["*"],
    expose_headers=["X-Filename", "Content-Disposition"],
)
for module in (auth, resumes, tailor, tracker, profile, autofill, jobs):
    app.include_router(module.router)


@app.get("/api/health")
def health():
    return {"ok": True}
