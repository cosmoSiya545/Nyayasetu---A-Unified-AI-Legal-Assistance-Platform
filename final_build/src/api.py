r"""
Standalone FastAPI server — use this to test your pipeline BEFORE
plugging it into the website, or as a quick demo on its own.

Run (from the src folder): ..\venv\Scripts\python.exe -m uvicorn api:app --reload --port 8001
Then POST to http://localhost:8001/query with:
    {"question": "my landlord won't return my deposit", "language": "en"}
"""
import os

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from contextlib import asynccontextmanager
from pipeline import init_pipeline, answer_query
from modernize_api import router as modernize_router


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_pipeline(use_fallback_llm=True)  # set True if Llama 2 access is still pending
    yield


app = FastAPI(lifespan=lifespan)

# Lets the React frontend (Vite dev server) call this service directly, e.g. for
# the document-modernization upload. Override with NYAYASETU_CORS_ORIGINS=a,b,c.
_cors_origins = [o.strip() for o in os.getenv(
    "NYAYASETU_CORS_ORIGINS", "http://localhost:5173,http://127.0.0.1:5173").split(",") if o.strip()]
app.add_middleware(CORSMiddleware, allow_origins=_cors_origins, allow_methods=["*"], allow_headers=["*"])
app.include_router(modernize_router)


class Query(BaseModel):
    question: str
    language: str = "en"  # "en", "hi", or "ur"


@app.post("/query")
def query_endpoint(q: Query):
    return answer_query(q.question, q.language)


@app.get("/health")
def health():
    return {"status": "ok"}
