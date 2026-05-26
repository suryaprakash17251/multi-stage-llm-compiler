import logging
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import Optional
from dotenv import load_dotenv
load_dotenv()

from backend.pipeline.runner import run_pipeline

logging.basicConfig(level=logging.INFO)
app = FastAPI(title="App Compiler API", version="1.0.0")
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])

class GenerateRequest(BaseModel):
    prompt: str
    model_override: Optional[str] = None
    api_key_override: Optional[str] = None
    model_config = {"protected_namespaces": ()}

@app.get("/health")
def health(): return {"status": "ok"}

@app.post("/generate")
def generate(req: GenerateRequest):
    if not req.prompt.strip():
        raise HTTPException(400, "prompt cannot be empty")
    if len(req.prompt) > 2000:
        raise HTTPException(400, "prompt too long")
    import os
    if req.model_override: os.environ["MODEL"] = req.model_override
    if req.api_key_override: os.environ["OPENAI_API_KEY"] = req.api_key_override
    try:
        result = run_pipeline(req.prompt.strip())
        return result.model_dump()
    except RuntimeError as e:
        raise HTTPException(503, f"LLM unavailable: {e}")
    except Exception as e:
        raise HTTPException(500, str(e))