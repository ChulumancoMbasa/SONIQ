import os
import random
from contextlib import asynccontextmanager
from fastapi import Depends, FastAPI, Header, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field
import core

@asynccontextmanager
async def lifespan(_):
    core.start()
    yield

def auth(x_soniq_key: str = Header("")):
    if os.getenv("SONIQ_KEY") and x_soniq_key != os.environ["SONIQ_KEY"]:
        raise HTTPException(401, "Wrong access key")

app = FastAPI(title="SONIQ API", lifespan=lifespan, dependencies=[Depends(auth)])
app.add_middleware(CORSMiddleware, allow_origins=os.getenv("SONIQ_ORIGINS", "http://localhost:3000").split(","), allow_methods=["*"], allow_headers=["*"])

class Request(BaseModel):
    prompt: str = Field(min_length=3, max_length=1000)
    seconds: float = Field(10, ge=1, le=47)
    seed: int | None = Field(None, ge=0, le=2**31 - 1)

@app.post("/jobs", status_code=202)
def create(r: Request):
    return {"id": core.create(r.prompt, r.seconds, r.seed if r.seed is not None else random.randrange(2**31))}

@app.get("/jobs/{job}")
def status(job: str):
    if not (j := core.get(job)):
        raise HTTPException(404, "Unknown job")
    return j

@app.get("/jobs/{job}/audio")
def audio(job: str):
    j = core.get(job)
    if not j or j["status"] != "completed":
        raise HTTPException(404, "No audio for this job")
    return FileResponse(core.DATA / f"{j['id']}.wav", media_type="audio/wav", filename=f"soniq-{j['id'][:8]}.wav")

@app.get("/health")
def health():
    try:
        import torch
        return {"gpu": torch.cuda.is_available()}
    except ImportError:
        return {"gpu": False}
