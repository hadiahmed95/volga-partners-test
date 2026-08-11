"""
FastAPI service exposing the transcription pipeline.

Endpoints:
  POST   /transcribe        -> upload audio, get a job_id back immediately
  GET    /status/{job_id}   -> check job status
  GET    /transcript/{job_id} -> fetch completed transcript
  DELETE /transcript/{job_id} -> delete a job's data

NOTE: Job queueing here is simulated with a simple in-memory dict + background
tasks, to keep the demo runnable without extra infra. In production this
would be backed by a real queue (Redis/RabbitMQ/SQS) and worker pool,
as described in the system design notes.
"""

import shutil
import uuid

from fastapi import BackgroundTasks, FastAPI, File, HTTPException, UploadFile

from app.transcriber import Transcriber

app = FastAPI(title="Transcription Pipeline")
transcriber = Transcriber(model_size="base")

# In-memory job store (swap for a real DB in production)
JOBS: dict[str, dict] = {}


def run_transcription_job(job_id: str, file_path: str):
    try:
        JOBS[job_id]["status"] = "processing"
        result = transcriber.transcribe(file_path)
        JOBS[job_id]["status"] = "completed"
        JOBS[job_id]["result"] = result
    except Exception as e:
        JOBS[job_id]["status"] = "failed"
        JOBS[job_id]["error"] = str(e)


@app.post("/transcribe")
async def transcribe(background_tasks: BackgroundTasks, file: UploadFile = File(...)):
    job_id = str(uuid.uuid4())
    temp_path = f"/tmp/{job_id}_{file.filename}"

    with open(temp_path, "wb") as f:
        shutil.copyfileobj(file.file, f)

    JOBS[job_id] = {"status": "pending", "result": None, "error": None}
    background_tasks.add_task(run_transcription_job, job_id, temp_path)

    return {"job_id": job_id, "status": "pending"}


@app.get("/status/{job_id}")
async def get_status(job_id: str):
    job = JOBS.get(job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")
    return {"job_id": job_id, "status": job["status"]}


@app.get("/transcript/{job_id}")
async def get_transcript(job_id: str):
    job = JOBS.get(job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")
    if job["status"] != "completed":
        raise HTTPException(status_code=400, detail=f"Job is {job['status']}, not ready yet")
    return job["result"]


@app.delete("/transcript/{job_id}")
async def delete_transcript(job_id: str):
    if job_id not in JOBS:
        raise HTTPException(status_code=404, detail="Job not found")
    del JOBS[job_id]
    return {"job_id": job_id, "deleted": True}
