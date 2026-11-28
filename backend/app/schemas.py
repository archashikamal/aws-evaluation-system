"""Pydantic schemas: shapes of API request and response bodies."""
from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class ORMModel(BaseModel):
    """Base for responses built from SQLAlchemy objects."""
    model_config = ConfigDict(from_attributes=True)


# ---- Questions ----
class ConceptCreate(BaseModel):
    concept_text: str
    weight: float = 1.0


class QuestionCreate(BaseModel):
    text: str
    max_marks: float = 10
    concepts: list[ConceptCreate] = []
    reference_answers: list[str] = []


class ConceptOut(ORMModel, ConceptCreate):
    id: int


class QuestionOut(ORMModel):
    id: int
    text: str
    max_marks: float
    concepts: list[ConceptOut] = []


# ---- Submissions ----
class SubmissionText(BaseModel):
    """JSON body for a typed (non-file) submission."""
    question_id: int
    student_id: str
    answer_text: str


class SubmissionCreate(SubmissionText):
    s3_key: str | None = None


class SubmissionOut(ORMModel, SubmissionCreate):
    id: int
    submitted_at: datetime
    s3_warning: str | None = None  # set when the file could not be saved to S3


# ---- Reviewer actions (final marks come from a human) ----
class ReviewIn(BaseModel):
    final_marks: float = Field(ge=0)
    comment: str | None = None


class ReviewerActionCreate(ReviewIn):
    evaluation_id: int


class ReviewerActionOut(ORMModel, ReviewerActionCreate):
    id: int


# ---- Evaluations (all marks are AI-recommended, not final) ----
class EvaluationOut(ORMModel):
    id: int
    submission_id: int
    relevance_score: float | None
    completeness_pct: float | None
    suggested_marks: float | None  # AI-recommended marks
    marks_label: str = "AI-recommended"  # reminds clients these are not final grades
    feedback_json: dict | None
    status: str


class EvaluationDetail(EvaluationOut):
    review: ReviewerActionOut | None = None  # the human decision, if any


class EvaluationListItem(BaseModel):
    """One row of the evaluator's list: AI-recommended marks next to the final marks."""
    evaluation_id: int
    submission_id: int
    student_id: str
    question_text: str
    max_marks: float
    answer_text: str
    ai_recommended_marks: float | None
    final_marks: float | None  # None until a reviewer decides
    comment: str | None
    status: str
    summary_feedback: str | None


# ---- Student dashboard ----
class HistoryItem(BaseModel):
    submission_id: int
    question_id: int
    submitted_at: datetime
    evaluation_id: int | None
    ai_recommended_marks: float | None
    final_marks: float | None  # only set after a reviewer decides
    max_marks: float
    status: str


class MissedConcept(BaseModel):
    concept_text: str
    times_missed: int


class StudentDashboard(BaseModel):
    student_id: str
    history: list[HistoryItem]
    average_concept_coverage_pct: float | None
    most_missed_concepts: list[MissedConcept]
