import asyncio
import json
from pathlib import Path
import queue
import sys

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
from fastapi.staticfiles import StaticFiles

from stratadb.core.jobs import JobManager
from stratadb.engines import get_engine_class, list_engine_metadata
from stratadb.models import ConnectionConfig, MigrationRequest, UriParseRequest


app = FastAPI(title="Strata API", version="0.1.1")
job_manager = JobManager()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/api/engines")
def get_engines():
    return {"engines": list_engine_metadata()}


@app.post("/api/parse-uri")
def parse_uri_endpoint(req: UriParseRequest):
    try:
        engine_cls = get_engine_class(req.engine)
        cfg = engine_cls.parse_uri(req.uri)
        return cfg.model_dump()
    except Exception as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.post("/api/test-connection")
def test_connection_endpoint(cfg: ConnectionConfig):
    try:
        engine_cls = get_engine_class(cfg.engine)
        summary = engine_cls.test_connection(cfg)
        return {"ok": True, "summary": summary}
    except Exception as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.post("/api/migrations")
def start_migration(req: MigrationRequest):
    if req.source.identity_key() == req.destination.identity_key():
        raise HTTPException(
            status_code=400,
            detail="Source and destination point to the exact same database.",
        )
    job_id = job_manager.start_job(req)
    return {"job_id": job_id}


@app.post("/api/migrations/{job_id}/cancel")
def cancel_migration(job_id: str):
    if not job_manager.cancel_job(job_id):
        raise HTTPException(status_code=404, detail="Migration job not found.")
    return {"ok": True}


@app.get("/api/migrations/{job_id}/events")
async def stream_events(job_id: str):
    job = job_manager.get_job(job_id)
    if job is None:
        raise HTTPException(status_code=404, detail="Migration job not found.")

    async def event_generator():
        history, sub = job.subscribe()
        try:
            for item in history:
                yield f"data: {json.dumps(item)}\n\n"
                if item["type"] == "finished":
                    return

            if sub is None:
                return

            while True:
                try:
                    item = await asyncio.to_thread(sub.get, True, 15)
                except queue.Empty:
                    yield ": keepalive\n\n"
                    continue

                yield f"data: {json.dumps(item)}\n\n"
                if item["type"] == "finished":
                    return
        finally:
            if sub is not None:
                job.unsubscribe(sub)

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        },
    )


def get_ui_dist_dir() -> Path:
    if getattr(sys, "frozen", False):
        return Path(sys._MEIPASS) / "stratadb" / "ui_dist"
    return Path(__file__).resolve().parent / "ui_dist"


DIST_DIR = get_ui_dist_dir()
if DIST_DIR.exists():
    app.mount("/", StaticFiles(directory=str(DIST_DIR), html=True), name="static")