"""
FastAPI Routes — POST /api/analyze  |  GET /api/results/:id
"""
import uuid
import asyncio
from datetime import datetime, timezone
from fastapi import APIRouter, HTTPException, BackgroundTasks
from pydantic import BaseModel, field_validator
from urllib.parse import urlparse

from models.database import create_job, update_job_status, get_job
from core.analyzer import run_analysis

router = APIRouter()


class AnalyzeRequest(BaseModel):
    url: str

    @field_validator("url")
    @classmethod
    def validate_url(cls, v: str) -> str:
        v = v.strip()
        if not v:
            raise ValueError("URL cannot be empty.")
        if not v.startswith(("http://", "https://")):
            v = "https://" + v
        parsed = urlparse(v)
        if not parsed.netloc:
            raise ValueError("Invalid URL.")
        return v


async def _run_job(job_id: str, url: str):
    try:
        result = await run_analysis(url)
        if result.get("error"):
            await update_job_status(
                job_id, "failed",
                error=result["error"],
                completed_at=datetime.now(timezone.utc).isoformat()
            )
        else:
            await update_job_status(
                job_id, "completed",
                result=result,
                completed_at=datetime.now(timezone.utc).isoformat()
            )
    except Exception as e:
        await update_job_status(
            job_id, "failed",
            error=str(e),
            completed_at=datetime.now(timezone.utc).isoformat()
        )


@router.post("/analyze")
async def analyze(req: AnalyzeRequest, background_tasks: BackgroundTasks):
    """
    Start an SEO analysis job.
    Returns: { job_id, status, message }
    """
    job_id = str(uuid.uuid4())
    created_at = datetime.now(timezone.utc).isoformat()
    await create_job(job_id, req.url, created_at)
    background_tasks.add_task(_run_job, job_id, req.url)
    return {
        "job_id": job_id,
        "status": "pending",
        "url": req.url,
        "message": "Analysis started. Poll /api/results/{job_id} for results.",
    }


@router.get("/results/{job_id}")
async def get_results(job_id: str):
    """
    Get the analysis result for a given job ID.
    Returns: { job_id, status, url, created_at, completed_at, result, error }
    """
    job = await get_job(job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Job not found.")
    return {
        "job_id": job["id"],
        "status": job["status"],
        "url": job["url"],
        "created_at": job["created_at"],
        "completed_at": job.get("completed_at"),
        "error": job.get("error"),
        "result": job.get("result"),
    }
