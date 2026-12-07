import uuid
from fastapi import FastAPI, BackgroundTasks, HTTPException
from pydantic import BaseModel
from app.core.security import validate_url
from app.crawler.fetch import crawl
from app.crawler.extract import extract_page

app = FastAPI(title="SiteGuide API")
JOBS: dict[str, dict] = {}

class AnalyzeIn(BaseModel):
    url: str

async def run_pipeline(job_id: str, url: str):
    JOBS[job_id]["status"] = "crawling"
    try:
        pages = await crawl(url)
        docs = [{**extract_page(p["html"]), "url": p["url"]} for p in pages]
        docs = [d for d in docs if len(d["text"]) > 200]
        JOBS[job_id].update(status="done", pages=len(docs), docs=docs)
        # TODO: chunk -> embed -> Chroma -> LLM паспорт сайта
    except Exception as e:
        JOBS[job_id].update(status="error", error=str(e))

@app.post("/api/analyze")
async def analyze(body: AnalyzeIn, bg: BackgroundTasks):
    try:
        url = validate_url(body.url)
    except ValueError as e:
        raise HTTPException(400, str(e))
    job_id = uuid.uuid4().hex
    JOBS[job_id] = {"status": "queued", "url": url}
    bg.add_task(run_pipeline, job_id, url)
    return {"job_id": job_id}

@app.get("/api/jobs/{job_id}")
async def job(job_id: str):
    if job_id not in JOBS:
        raise HTTPException(404)
    return JOBS[job_id]
