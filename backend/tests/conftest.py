"""Shared test setup. Bedrock and S3 are always mocked: tests never touch AWS."""
import os
import tempfile

# Must be set BEFORE the app is imported so it uses a throwaway database
os.environ["DATABASE_URL"] = f"sqlite:///{tempfile.mkdtemp()}/test.db"
os.environ["USE_MOCK_BEDROCK"] = "false"  # tests mock call_model themselves
os.environ["S3_BUCKET"] = ""

import json

import pytest
from fastapi.testclient import TestClient

from app import models
from app.database import Base, SessionLocal, engine
from app.main import app
from app.services import bedrock_service

# A rubric used by most tests: weights 2:1:1 -> concept maxes 5, 2.5, 2.5 of 10 marks
CONCEPTS = [
    {"concept_text": "Light energy is converted", "weight": 2},
    {"concept_text": "Chlorophyll absorbs sunlight", "weight": 1},
    {"concept_text": "Produces glucose and oxygen", "weight": 1},
]
QUESTION = "Explain photosynthesis in plants."
GOOD_ANSWER = "Plants use chlorophyll to absorb sunlight and make glucose."


def model_reply(marks=(5, 2.5, 2.5), relevance=9, **extra) -> str:
    """Build a model reply (JSON text) for the 3-concept rubric."""
    data = {
        "concepts": [
            {"concept_id": i, "status": "covered", "evidence": "x", "marks_awarded": m}
            for i, m in enumerate(marks, start=1)
        ],
        "relevance_score": relevance,
        "factual_errors": [],
        "suggested_marks": 0,
        "strengths": ["good"],
        "improvements": ["more detail"],
        "summary_feedback": "ok",
    }
    data.update(extra)
    return json.dumps(data)


@pytest.fixture
def fake_model(monkeypatch):
    """Replace call_model. Set .replies to a list of strings; .calls records the prompts."""
    class Fake:
        replies = []
        calls = []

    fake = Fake()
    fake.replies, fake.calls = [], []

    def call_model(system_prompt, user_prompt):
        fake.calls.append((system_prompt, user_prompt))
        return fake.replies.pop(0)

    monkeypatch.setattr(bedrock_service, "call_model", call_model)
    return fake


@pytest.fixture(autouse=True)
def clean_db():
    """Fresh empty tables for every test."""
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)


@pytest.fixture
def client():
    return TestClient(app)


@pytest.fixture
def question_id():
    """A saved question with the 3-concept rubric; returns its id."""
    db = SessionLocal()
    q = models.Question(text=QUESTION, max_marks=10)
    q.concepts = [models.ReferenceConcept(**c) for c in CONCEPTS]
    db.add(q)
    db.commit()
    qid = q.id
    db.close()
    return qid
