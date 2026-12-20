import html
import json
import threading
import uuid
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime
from pathlib import Path
from typing import Literal

from fastapi import FastAPI, HTTPException, Request, Response
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field
from starlette.middleware.trustedhost import TrustedHostMiddleware

from core.generation import configured
from core.pipeline import analyze
from core.source import inventory

app = FastAPI(title="AI Tenant Isolation Tester")
app.add_middleware(
    TrustedHostMiddleware, allowed_hosts=["localhost", "127.0.0.1", "testserver"]
)
store = Path("data")
store.mkdir(exist_ok=True)
pool = ThreadPoolExecutor(1)
lock = threading.RLock()
jobs = {}
active = {}


class Options(BaseModel):
    project: Literal["weak", "strong"]
    timeout: int = Field(45, ge=5, le=120)
    memory: int = Field(512, ge=320, le=1024)
    cpu: float = Field(1, ge=0.5, le=2)
    generate: bool = True
    mode: Literal["template", "llm"] = "template"


def save(job):
    tmp = store / (job["id"] + ".tmp")
    tmp.write_text(json.dumps(job), encoding="utf8")
    tmp.replace(tmp.with_suffix(".json"))
    jobs[job["id"]] = job


for file in store.glob("*.json"):
    job = json.loads(file.read_text(encoding="utf8"))
    if job["status"] in ("pending", "running"):
        job.update(status="failed", error="Interrupted by restart")
        save(job)
    jobs[job["id"]] = job


def new(name):
    return {
        "id": uuid.uuid4().hex,
        "project": name,
        "created": datetime.now(UTC).isoformat(),
        "status": "pending",
        "events": [],
    }


def worker(job, opts, stop):
    def event(stage):
        with lock:
            if stop.is_set():
                raise InterruptedError
            job["status"] = "running"
            job["events"].append(stage)
            save(job)

    try:
        report = analyze(opts, stop, event)
        event("Report creation")
        with lock:
            job.update(status="completed", report=report)
    except InterruptedError:
        job["status"] = "cancelled"
    except Exception as exc:  # noqa: BLE001 - record all failures at the job boundary
        job.update(
            status="failed",
            error=f"{type(exc).__name__} · Check Docker and runner image",
        )
    finally:
        with lock:
            if stop.is_set():
                job.update(status="cancelled")
                job.pop("report", None)
            active.pop(job["id"], None)
            save(job)


@app.middleware("http")
async def local(request: Request, next_call):
    if request.method == "POST" and request.headers.get("origin") not in (
        None,
        str(request.base_url).rstrip("/"),
    ):
        return Response(status_code=403)
    return await next_call(request)


@app.get("/api/health")
def health():
    return {"status": "ok", "generator": "template", "llm": configured()}


@app.get("/api/demos")
def demos():
    return ["weak", "strong"]


@app.get("/api/jobs")
def history():
    with lock:
        return sorted(
            [json.loads(json.dumps(j)) for j in jobs.values()],
            key=lambda j: j["created"],
            reverse=True,
        )[:100]


@app.post("/api/jobs", status_code=202)
def create(opts: Options):
    if opts.generate and opts.mode == "llm" and not configured():
        raise HTTPException(422, "LLM provider disabled")
    with lock:
        if len(active) >= 4:
            raise HTTPException(429, "Queue full")
        job = new(opts.project)
        job["settings"] = opts.model_dump()
        stop = active[job["id"]] = threading.Event()
        save(job)
        pool.submit(worker, job, opts, stop)
        return {"id": job["id"]}


@app.post("/api/upload", status_code=201)
async def upload(request: Request):
    data = bytearray()
    async for chunk in request.stream():
        if len(data) + len(chunk) > 2000000:
            raise HTTPException(413, "Archive too large")
        data.extend(chunk)
    try:
        rows = inventory(data)
    except Exception:  # noqa: BLE001 - malformed archives must fail closed
        raise HTTPException(400, "Invalid or unsupported Python archive")
    job = new("ZIP inventory")
    job.update(
        status="completed",
        events=["Static analysis"],
        report={"scope": "Static inventory only", "inventory": rows, "score": None},
    )
    with lock:
        save(job)
    return {"id": job["id"]}


@app.get("/api/jobs/{key}")
def get(key: str):
    with lock:
        if key not in jobs:
            raise HTTPException(404, "Unknown job")
        return json.loads(json.dumps(jobs[key]))


@app.post("/api/jobs/{key}/cancel")
def cancel(key: str):
    with lock:
        if key not in active:
            raise HTTPException(409, "Job inactive")
        active[key].set()
        return {"requested": True}


@app.get("/api/jobs/{key}/results")
def results(key: str):
    job = get(key)
    if "report" not in job:
        raise HTTPException(409, "No report")
    return job["report"]


@app.get("/api/jobs/{key}/download/{kind}")
def download(key: str, kind: Literal["json", "html", "py"]):
    report = results(key)
    body = json.dumps(get(key), indent=2, ensure_ascii=False)
    if kind == "html":
        body = (
            '<meta charset="utf-8"><title>Isolation report</title><style>pre{white-space:pre-wrap}</style><h1>Tenant isolation report</h1><pre>'
            + html.escape(body)
            + "</pre>"
        )
    if kind == "py":
        if not report.get("validated"):
            raise HTTPException(404, "No validated test")
        body = report["test"]
    return Response(
        body,
        media_type={
            "html": "text/html",
            "py": "text/plain",
            "json": "application/json",
        }[kind],
        headers={
            "Content-Disposition": f'attachment; filename="test_{key}.{kind}"',
            "Content-Security-Policy": "default-src 'none'",
        },
    )


app.mount("/", StaticFiles(directory="ui/dist", html=True, check_dir=False))
