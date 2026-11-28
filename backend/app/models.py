"""SQLAlchemy table definitions."""
from datetime import datetime

from sqlalchemy import JSON, DateTime, Float, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .database import Base


class Question(Base):
    """A question set by the teacher."""
    __tablename__ = "questions"

    id: Mapped[int] = mapped_column(primary_key=True)
    text: Mapped[str] = mapped_column(Text)
    max_marks: Mapped[float] = mapped_column(Float, default=10)

    concepts = relationship("ReferenceConcept", back_populates="question", cascade="all, delete-orphan")
    reference_answers = relationship("ReferenceAnswer", back_populates="question", cascade="all, delete-orphan")
    submissions = relationship("Submission", back_populates="question")


class ReferenceConcept(Base):
    """A key concept an ideal answer should cover, with an importance weight."""
    __tablename__ = "reference_concepts"

    id: Mapped[int] = mapped_column(primary_key=True)
    question_id: Mapped[int] = mapped_column(ForeignKey("questions.id"))
    concept_text: Mapped[str] = mapped_column(Text)
    weight: Mapped[float] = mapped_column(Float, default=1.0)

    question = relationship("Question", back_populates="concepts")


class ReferenceAnswer(Base):
    """A model/ideal answer for a question."""
    __tablename__ = "reference_answers"

    id: Mapped[int] = mapped_column(primary_key=True)
    question_id: Mapped[int] = mapped_column(ForeignKey("questions.id"))
    answer_text: Mapped[str] = mapped_column(Text)

    question = relationship("Question", back_populates="reference_answers")


class Submission(Base):
    """A student's answer to a question."""
    __tablename__ = "submissions"

    id: Mapped[int] = mapped_column(primary_key=True)
    question_id: Mapped[int] = mapped_column(ForeignKey("questions.id"))
    student_id: Mapped[str] = mapped_column(String(100))
    answer_text: Mapped[str] = mapped_column(Text)
    s3_key: Mapped[str | None] = mapped_column(String(500), nullable=True)  # optional uploaded file
    submitted_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

    question = relationship("Question", back_populates="submissions")
    evaluations = relationship("Evaluation", back_populates="submission")


class Evaluation(Base):
    """AI output for a submission. All values here are AI-recommended, NOT final grades."""
    __tablename__ = "evaluations"

    id: Mapped[int] = mapped_column(primary_key=True)
    submission_id: Mapped[int] = mapped_column(ForeignKey("submissions.id"))
    relevance_score: Mapped[float | None] = mapped_column(Float, nullable=True)
    completeness_pct: Mapped[float | None] = mapped_column(Float, nullable=True)
    suggested_marks: Mapped[float | None] = mapped_column(Float, nullable=True)  # AI-recommended marks
    feedback_json: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    status: Mapped[str] = mapped_column(String(30), default="pending_review")  # pending_review / reviewed

    submission = relationship("Submission", back_populates="evaluations")
    reviewer_actions = relationship("ReviewerAction", back_populates="evaluation")


class ReviewerAction(Base):
    """A human reviewer's decision. final_marks here are the real grade."""
    __tablename__ = "reviewer_actions"

    id: Mapped[int] = mapped_column(primary_key=True)
    evaluation_id: Mapped[int] = mapped_column(ForeignKey("evaluations.id"))
    final_marks: Mapped[float] = mapped_column(Float)
    comment: Mapped[str | None] = mapped_column(Text, nullable=True)

    evaluation = relationship("Evaluation", back_populates="reviewer_actions")
