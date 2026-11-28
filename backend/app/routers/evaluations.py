"""Run the AI evaluation, fetch it, and record the human reviewer's final marks."""
from botocore.exceptions import BotoCoreError, ClientError
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from .. import models, schemas
from ..database import get_db
from ..services import evaluator

router = APIRouter(prefix="/evaluations", tags=["evaluations"])


def _detail(evaluation: models.Evaluation) -> schemas.EvaluationDetail:
    """Build the response, attaching the latest reviewer decision if there is one."""
    out = schemas.EvaluationDetail.model_validate(evaluation)
    if evaluation.reviewer_actions:
        out.review = schemas.ReviewerActionOut.model_validate(evaluation.reviewer_actions[-1])
    return out


@router.post("/{submission_id}", response_model=schemas.EvaluationDetail, status_code=201)
def evaluate_submission(submission_id: int, db: Session = Depends(get_db)):
    """Ask the AI to evaluate a submission. Marks are AI-recommended only."""
    submission = db.get(models.Submission, submission_id)
    if submission is None:
        raise HTTPException(404, "Submission not found")
    question = submission.question
    if not question.concepts:
        raise HTTPException(422, "This question has no rubric concepts yet")

    concepts = [{"concept_text": c.concept_text, "weight": c.weight} for c in question.concepts]
    try:
        result = evaluator.evaluate_answer(question.text, question.max_marks, concepts, submission.answer_text)
    except evaluator.EvaluationError as e:
        raise HTTPException(502, f"AI evaluation failed: {e}")
    except (BotoCoreError, ClientError, RuntimeError) as e:
        raise HTTPException(502, f"AI service unavailable: {e}")

    evaluation = models.Evaluation(
        submission_id=submission.id,
        relevance_score=result.relevance_score,
        completeness_pct=result.completeness_pct,
        suggested_marks=result.suggested_marks,  # AI-recommended
        feedback_json=result.feedback,
        status="pending_review",
    )
    db.add(evaluation)
    db.commit()
    db.refresh(evaluation)
    return _detail(evaluation)


@router.get("", response_model=list[schemas.EvaluationListItem])
def list_evaluations(db: Session = Depends(get_db)):
    """All evaluations, newest first, for the evaluator page."""
    evaluations = db.scalars(select(models.Evaluation).order_by(models.Evaluation.id.desc())).all()
    items = []
    for ev in evaluations:
        sub = ev.submission
        review = ev.reviewer_actions[-1] if ev.reviewer_actions else None
        items.append(schemas.EvaluationListItem(
            evaluation_id=ev.id,
            submission_id=sub.id,
            student_id=sub.student_id,
            question_text=sub.question.text,
            max_marks=sub.question.max_marks,
            answer_text=sub.answer_text,
            ai_recommended_marks=ev.suggested_marks,
            final_marks=review.final_marks if review else None,
            comment=review.comment if review else None,
            status=ev.status,
            summary_feedback=(ev.feedback_json or {}).get("summary_feedback"),
        ))
    return items


@router.get("/{evaluation_id}", response_model=schemas.EvaluationDetail)
def get_evaluation(evaluation_id: int, db: Session = Depends(get_db)):
    evaluation = db.get(models.Evaluation, evaluation_id)
    if evaluation is None:
        raise HTTPException(404, "Evaluation not found")
    return _detail(evaluation)


@router.put("/{evaluation_id}/review", response_model=schemas.ReviewerActionOut)
def review_evaluation(evaluation_id: int, body: schemas.ReviewIn, db: Session = Depends(get_db)):
    """The human reviewer sets the final marks (and optional comment)."""
    evaluation = db.get(models.Evaluation, evaluation_id)
    if evaluation is None:
        raise HTTPException(404, "Evaluation not found")
    max_marks = evaluation.submission.question.max_marks
    if body.final_marks > max_marks:
        raise HTTPException(422, f"final_marks cannot exceed max marks ({max_marks})")

    # One decision per evaluation: update it if the reviewer changes their mind
    action = db.scalars(
        select(models.ReviewerAction).where(models.ReviewerAction.evaluation_id == evaluation_id)
    ).first()
    if action is None:
        action = models.ReviewerAction(evaluation_id=evaluation_id)
        db.add(action)
    action.final_marks = body.final_marks
    action.comment = body.comment
    evaluation.status = "reviewed"
    db.commit()
    db.refresh(action)
    return action
