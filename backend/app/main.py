"""FastAPI entry point. Run with: uvicorn app.main:app --reload"""
import os

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from . import models  # noqa: F401  (import so tables are registered on Base)
from .database import Base, engine
from .routers import dashboard, evaluations, questions, submissions

app = FastAPI(title="AI-Based Descriptive Answer Evaluation and Feedback System")

# Allow the React dev server to call this API
origins = os.getenv("CORS_ORIGINS", "http://localhost:5173").split(",")
app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Create tables if they don't exist (fine for a simple SQLite setup)
Base.metadata.create_all(bind=engine)

app.include_router(questions.router)
app.include_router(submissions.router)
app.include_router(evaluations.router)
app.include_router(dashboard.router)


@app.get("/health")
def health():
    """Simple check that the API is up."""
    return {"status": "ok"}
