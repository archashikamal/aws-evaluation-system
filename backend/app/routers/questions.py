"""Question bank endpoints: list, get one, create."""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from .. import models, schemas
from ..database import get_db

router = APIRouter(prefix="/questions", tags=["questions"])


@router.get("", response_model=list[schemas.QuestionOut])
def list_questions(db: Session = Depends(get_db)):
    return db.scalars(select(models.Question).order_by(models.Question.id)).all()


@router.get("/{question_id}", response_model=schemas.QuestionOut)
def get_question(question_id: int, db: Session = Depends(get_db)):
    question = db.get(models.Question, question_id)
    if question is None:
        raise HTTPException(404, "Question not found")
    return question


@router.post("", response_model=schemas.QuestionOut, status_code=201)
def create_question(body: schemas.QuestionCreate, db: Session = Depends(get_db)):
    """Create a question with its rubric concepts and optional reference answers."""
    if not body.text.strip():
        raise HTTPException(422, "Question text is required")
    if body.max_marks <= 0:
        raise HTTPException(422, "max_marks must be greater than 0")
    if any(c.weight <= 0 for c in body.concepts):
        raise HTTPException(422, "Concept weights must be greater than 0")

    question = models.Question(text=body.text.strip(), max_marks=body.max_marks)
    question.concepts = [models.ReferenceConcept(concept_text=c.concept_text, weight=c.weight) for c in body.concepts]
    question.reference_answers = [models.ReferenceAnswer(answer_text=a) for a in body.reference_answers]
    db.add(question)
    db.commit()
    db.refresh(question)
    return question
