"""Student dashboard: history, average concept coverage, most-missed concepts."""
from collections import Counter

from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session

from .. import models, schemas
from ..database import get_db

router = APIRouter(prefix="/dashboard", tags=["dashboard"])

# How much of a concept counts as achieved for each status
COVERAGE = {"covered": 1.0, "partial": 0.5, "missing": 0.0}


@router.get("/student/{student_id}", response_model=schemas.StudentDashboard)
def student_dashboard(student_id: str, db: Session = Depends(get_db)):
    submissions = db.scalars(
        select(models.Submission)
        .where(models.Submission.student_id == student_id)
        .order_by(models.Submission.submitted_at.desc())
    ).all()

    history, coverages, missed = [], [], Counter()
    for sub in submissions:
        # Use the most recent evaluation of each submission
        evaluation = max(sub.evaluations, key=lambda e: e.id, default=None)
        final_marks = None
        if evaluation and evaluation.reviewer_actions:
            final_marks = evaluation.reviewer_actions[-1].final_marks

        history.append(schemas.HistoryItem(
            submission_id=sub.id,
            question_id=sub.question_id,
            submitted_at=sub.submitted_at,
            evaluation_id=evaluation.id if evaluation else None,
            ai_recommended_marks=evaluation.suggested_marks if evaluation else None,
            final_marks=final_marks,
            max_marks=sub.question.max_marks,
            status=evaluation.status if evaluation else "not_evaluated",
        ))

        # Concept coverage for this evaluation (from the stored AI feedback)
        concepts = (evaluation.feedback_json or {}).get("concepts", []) if evaluation else []
        if concepts:
            coverages.append(sum(COVERAGE.get(c.get("status"), 0) for c in concepts) / len(concepts))
            missed.update(c["concept_text"] for c in concepts if c.get("status") == "missing")

    average = round(100 * sum(coverages) / len(coverages), 1) if coverages else None
    return schemas.StudentDashboard(
        student_id=student_id,
        history=history,
        average_concept_coverage_pct=average,
        most_missed_concepts=[
            schemas.MissedConcept(concept_text=text, times_missed=n) for text, n in missed.most_common(5)
        ],
    )
