"""Secure HTTP API for the first AI Video Agent workflow.

Run from the backend directory with:
    uvicorn app.api:app --reload --port 8000

Secret values from .env are never returned to the browser.
"""

from dataclasses import asdict
from typing import Literal
import json
import time

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field

from brand_checker import check_script
from config import settings
from database import get_script, initialize_database, save_script, update_script_status
from gemini_service import generate_script_with_gemini
from script_generator import create_script
from hyperframes_renderer import OUTPUT_DIR, render_hyperframes_video
from engine_manager import ENGINES, engine_statuses, get_job, start_job
from agent import choose_engine


class PlanRequest(BaseModel):
    """The safe, non-secret information sent by the frontend."""

    idea: str = Field(min_length=3, max_length=2000)
    duration: int = Field(default=10, ge=5, le=60)
    format: Literal["16:9", "9:16", "1:1"] = "16:9"
    narration: bool = False
    music: bool = True
    visual_style: str = Field(default="premium cinematic", max_length=80)
    font_family: str = Field(default="modern sans-serif", max_length=80)
    reference_image_count: int = Field(default=0, ge=0, le=8)


class RenderRequest(BaseModel):
    duration: int = Field(default=10, ge=5, le=60)


class GenerateRequest(BaseModel):
    engine: Literal["huashu", "hyperframes"]
    prompt: str = Field(min_length=3, max_length=4000)


class AgentRequest(BaseModel):
    prompt: str = Field(min_length=3, max_length=4000)


app = FastAPI(
    title="AI Video Agent API",
    version="0.1.0",
    description="Creates and stores storyboard plans for local video generation.",
)

OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
app.mount("/videos", StaticFiles(directory=OUTPUT_DIR), name="videos")

# Only local development origins are allowed for this MVP.
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://127.0.0.1:5500",
        "http://localhost:5500",
    ],
    allow_credentials=False,
    allow_methods=["GET", "POST"],
    allow_headers=["Content-Type"],
)


@app.on_event("startup")
def startup() -> None:
    initialize_database()


@app.get("/api/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.get("/api/engines")
def engines() -> dict:
    return {"engines": engine_statuses()}


@app.post("/api/generate")
def generate(request: GenerateRequest) -> dict:
    try:
        return start_job(request.engine, request.prompt.strip())
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    except RuntimeError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc


@app.post("/api/agent/recommend")
def agent_recommend(request: AgentRequest) -> dict:
    decision = choose_engine(request.prompt.strip())
    available = {item["engine"]: item for item in engine_statuses()}
    return {
        "engine": decision.engine,
        "engine_status": available[decision.engine]["status"],
        "reason": decision.reason,
        "creative_direction": decision.creative_direction,
    }


@app.post("/api/agent/generate")
def agent_generate(request: AgentRequest) -> dict:
    prompt = request.prompt.strip()
    decision = choose_engine(prompt)
    available = {item["engine"]: item for item in engine_statuses()}
    if available[decision.engine]["status"] != "installed":
        raise HTTPException(
            status_code=409,
            detail=f"The agent selected {decision.engine}, but that engine is not installed. Use a direct engine tab or install the selected skill.",
        )
    try:
        job = start_job(decision.engine, prompt)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    except RuntimeError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc
    return {
        "job_id": job["job_id"],
        "engine": decision.engine,
        "reason": decision.reason,
        "creative_direction": decision.creative_direction,
    }


@app.get("/api/jobs/{job_id}")
def job_status(job_id: str) -> dict:
    job = get_job(job_id)
    if job is None:
        raise HTTPException(status_code=404, detail="Job not found.")
    return job


@app.get("/api/jobs/{job_id}/events")
def job_events(job_id: str) -> StreamingResponse:
    if get_job(job_id) is None:
        raise HTTPException(status_code=404, detail="Job not found.")

    def event_stream():
        sent = 0
        while True:
            job = get_job(job_id)
            if job is None:
                break
            logs = job["logs"]
            while sent < len(logs):
                yield f"data: {json.dumps(logs[sent])}\n\n"
                sent += 1
            if job["status"] in {"completed", "failed", "timeout"}:
                yield f"event: complete\ndata: {json.dumps(job)}\n\n"
                break
            yield ": heartbeat\n\n"
            time.sleep(0.4)

    return StreamingResponse(event_stream(), media_type="text/event-stream", headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"})


@app.post("/api/plan")
def create_video_plan(request: PlanRequest) -> dict:
    """Generate, check, and save one storyboard plan."""

    idea = request.idea.strip()
    if not idea:
        raise HTTPException(status_code=422, detail="The video idea cannot be empty.")

    script = None
    generation_mode = "local"

    if settings.gemini_api_key:
        try:
            script = generate_script_with_gemini(idea, settings)
            generation_mode = "gemini"
        except Exception:
            # Keep the demo usable if Gemini is unavailable. Do not return the
            # exception because it could reveal environment or provider data.
            script = None

    if script is None:
        script = create_script(idea)

    brand_result = check_script(script)
    script_id = save_script(script, brand_result.approved)

    return {
        "script_id": script_id,
        "generation_mode": generation_mode,
        "settings": {
            "duration": request.duration,
            "format": request.format,
            "narration": request.narration,
            "music": request.music,
            "visual_style": request.visual_style,
            "font_family": request.font_family,
            "reference_image_count": request.reference_image_count,
        },
        "script": asdict(script),
        "brand_check": asdict(brand_result),
    }


@app.post("/api/render/{script_id}")
def render_video(script_id: int, request: RenderRequest | None = None) -> dict:
    """Render an approved storyboard and return a browser-openable video URL."""
    stored = get_script(script_id)
    if stored is None:
        raise HTTPException(status_code=404, detail="Storyboard not found.")

    script, brand_approved, approval_status = stored
    if not brand_approved:
        raise HTTPException(status_code=400, detail="This storyboard needs brand review before rendering.")
    if approval_status not in {"PENDING_APPROVAL", "APPROVED"}:
        raise HTTPException(status_code=409, detail="This storyboard cannot be rendered in its current state.")

    update_script_status(script_id, "RENDERING")
    try:
        output_path = render_hyperframes_video(script, script_id, (request or RenderRequest()).duration)
    except Exception:
        update_script_status(script_id, "RENDER_FAILED")
        raise HTTPException(status_code=500, detail="Video rendering failed. Check the backend terminal for details.")

    update_script_status(script_id, "COMPLETED", output_path)
    return {
        "script_id": script_id,
        "status": "COMPLETED",
        "renderer": "hyperframes",
        "video_url": f"/videos/{output_path.name}",
    }
