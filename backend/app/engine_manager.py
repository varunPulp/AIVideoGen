"""Safe local adapters for the three video engines."""

from __future__ import annotations

from dataclasses import asdict
from datetime import datetime, timezone
import shutil
from pathlib import Path
from threading import Lock, Thread, Timer
from uuid import uuid4

from hyperframes_renderer import render_hyperframes_video
from huashu_renderer import render_creative_video
from script_generator import create_script


PROJECT_ROOT = Path(__file__).resolve().parents[2]
SANDBOX_ROOT = PROJECT_ROOT / "engine_sandboxes"
JOB_TIMEOUT_SECONDS = 600
ENGINES = ("huashu", "hyperframes")

_job_lock = Lock()
_jobs: dict[str, dict] = {}


def engine_statuses() -> list[dict[str, str]]:
    """Return safe capability information without exposing environment values."""
    npx_ready = shutil.which("npx.cmd") or shutil.which("npx")
    huashu_ready = bool(npx_ready)
    hyperframes_ready = bool(npx_ready)
    return [
        {"engine": "huashu", "status": "installed" if huashu_ready else "missing", "detail": "Local Huashu renderer available." if huashu_ready else "npx is not available."},
        {"engine": "hyperframes", "status": "installed" if hyperframes_ready else "missing", "detail": "Local HyperFrames CLI available." if hyperframes_ready else "npx is not available."},
    ]


def get_job(job_id: str) -> dict | None:
    return _jobs.get(job_id)


def _log(job: dict, message: str) -> None:
    job["logs"].append({"time": datetime.now(timezone.utc).isoformat(), "message": message})


def _run(job_id: str, engine: str, prompt: str) -> None:
    job = _jobs[job_id]
    try:
        _log(job, f"Starting {engine} in an isolated working folder.")
        sandbox = SANDBOX_ROOT / job_id
        sandbox.mkdir(parents=True, exist_ok=True)
        job["sandbox"] = str(sandbox)
        _log(job, "Prompt accepted as one value; no shell command string was constructed.")

        script = create_script(prompt)
        job["script"] = asdict(script)
        _log(job, "Storyboard created locally.")

        if engine == "huashu":
            _log(job, "Rendering with Huashu Motion.")
            output = render_creative_video(script, int(job["numeric_id"]))
        else:
            _log(job, "Validating and rendering with HyperFrames.")
            output = render_hyperframes_video(script, int(job["numeric_id"]), 10)

        job["video_url"] = f"/videos/{output.name}"
        if job["status"] == "running":
            job["status"] = "completed"
            _log(job, "MP4 created successfully.")
    except Exception as exc:
        job["status"] = "failed"
        job["error"] = str(exc)[:500]
        _log(job, f"Generation failed: {job['error']}")
    finally:
        job["finished_at"] = datetime.now(timezone.utc).isoformat()
        job["lock_released"] = True
        _job_lock.release()


def start_job(engine: str, prompt: str) -> dict:
    if engine not in ENGINES:
        raise ValueError("Unknown engine.")
    if not prompt.strip():
        raise ValueError("Prompt cannot be empty.")
    if not _job_lock.acquire(blocking=False):
        raise RuntimeError("Another video job is already running. Please wait for it to finish.")

    job_id = uuid4().hex
    numeric_id = int(job_id[:8], 16)
    _jobs[job_id] = {
        "job_id": job_id,
        "numeric_id": numeric_id,
        "engine": engine,
        "status": "running",
        "prompt": prompt,
        "logs": [],
        "started_at": datetime.now(timezone.utc).isoformat(),
        "timeout_seconds": JOB_TIMEOUT_SECONDS,
    }
    Thread(target=_run, args=(job_id, engine, prompt), daemon=True).start()
    def mark_timeout() -> None:
        job = _jobs.get(job_id)
        if job and job["status"] == "running":
            job["status"] = "timeout"
            job["error"] = "The job exceeded the 10-minute safety timeout."
            _log(job, job["error"])
    timeout_timer = Timer(JOB_TIMEOUT_SECONDS, mark_timeout)
    timeout_timer.daemon = True
    timeout_timer.start()
    return _jobs[job_id]
