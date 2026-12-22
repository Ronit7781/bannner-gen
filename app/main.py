from functools import lru_cache
import logging
from pathlib import Path

from fastapi import Depends, FastAPI, HTTPException
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles

from app.generator import generate
from app.intent import resolve
from app.llm import LLMClient, get_client
from app.schemas import GenerateRequest, GenerateResponse

STATIC = Path(__file__).resolve().parent.parent / "static"
log = logging.getLogger("banner-gen")
app = FastAPI(title="AI Banner and Emailer Generator")
app.mount("/static", StaticFiles(directory=STATIC), name="static")


@lru_cache
def client_dep() -> LLMClient:
    return get_client()


@app.get("/")
def index():
    return FileResponse(STATIC / "index.html")


@app.get("/api/health")
def health(client: LLMClient = Depends(client_dep)):
    return {"status": "ok", "mode": client.mode}


@app.post("/api/generate", response_model=GenerateResponse)
def create(req: GenerateRequest, client: LLMClient = Depends(client_dep)):
    req = resolve(req)
    try:
        result = generate(req, client)
    except Exception as error:
        log.exception("Generation failed")
        raise HTTPException(status_code=502, detail=f"The AI service failed: {type(error).__name__}: {str(error)[:200]}")
    return GenerateResponse(
        html=result.html, valid=result.valid, attempts=result.attempts, errors=result.errors, mode=client.mode,
        kind=req.kind, width=req.width, height=req.height,
    )


@app.exception_handler(Exception)
async def unexpected(request, error):
    log.exception("Unhandled error")
    return JSONResponse(status_code=500, content={"detail": f"Server error: {type(error).__name__}: {str(error)[:200]}"})
