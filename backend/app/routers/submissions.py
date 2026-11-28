"""POST /submissions: accept a typed answer (JSON) or a file (multipart form).
Files and typed answers are both stored in S3 (when S3_BUCKET is set)."""
from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import ValidationError
from sqlalchemy.orm import Session

from .. import models, schemas
from ..database import get_db
from ..services import s3_service, text_extractor

router = APIRouter(prefix="/submissions", tags=["submissions"])


@router.post("", response_model=schemas.SubmissionOut, status_code=201)
async def create_submission(request: Request, db: Session = Depends(get_db)):
    """JSON body: {question_id, student_id, answer_text}.
    Multipart form: question_id, student_id and either `file` (PDF/DOCX/TXT) or answer_text."""
    s3_key, s3_warning = None, None
    file_uploaded = False  # True when the student attached a file (already stored below)

    if "application/json" in request.headers.get("content-type", ""):
        # --- typed answer ---
        try:
            body = schemas.SubmissionText(**(await request.json()))
        except (ValidationError, ValueError, TypeError) as e:
            raise HTTPException(422, f"Invalid request body: {e}")
        question_id, student_id, answer_text = body.question_id, body.student_id, body.answer_text
    else:
        # --- multipart form, optionally with a file ---
        form = await request.form()
        try:
            question_id = int(form.get("question_id"))
        except (TypeError, ValueError):
            raise HTTPException(422, "question_id must be a number")
        student_id = (form.get("student_id") or "").strip()
        answer_text = form.get("answer_text") or ""
        upload = form.get("file")

        if upload is not None and getattr(upload, "filename", ""):
            # Read one byte past the limit so we can tell the file is too big
            file_uploaded = True
            data = await upload.read(text_extractor.MAX_FILE_BYTES + 1)
            try:
                answer_text = text_extractor.extract_text(upload.filename, data)
            except text_extractor.TextExtractionError as e:
                raise HTTPException(422, str(e))
            # Keep the original file in S3; a failure must not lose the submission
            try:
                s3_key = s3_service.upload_file(data, upload.filename, upload.content_type)
            except s3_service.S3UploadError as e:
                s3_warning = f"Answer saved, but the file was not stored in S3: {e}"

    if not student_id:
        raise HTTPException(422, "student_id is required")
    if not answer_text.strip():
        raise HTTPException(422, "Provide answer_text or a file with text")
    if db.get(models.Question, question_id) is None:
        raise HTTPException(404, "Question not found")

    # Typed answers have no file, so archive the text itself in S3 as a .txt object.
    # Skipped when no bucket is configured; a failure must not lose the submission.
    if not file_uploaded and s3_service.is_configured():
        try:
            s3_key = s3_service.upload_file(
                answer_text.encode("utf-8"), "answer.txt", "text/plain; charset=utf-8"
            )
        except s3_service.S3UploadError as e:
            s3_warning = f"Answer saved, but it was not archived in S3: {e}"

    submission = models.Submission(
        question_id=question_id, student_id=student_id, answer_text=answer_text, s3_key=s3_key
    )
    db.add(submission)
    db.commit()
    db.refresh(submission)

    out = schemas.SubmissionOut.model_validate(submission)
    out.s3_warning = s3_warning
    return out
