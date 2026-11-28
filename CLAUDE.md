# CLAUDE.md

Project: **AI-Based Descriptive Answer Evaluation and Feedback System**

Students submit descriptive answers; the system uses Amazon Bedrock to suggest marks and feedback. Teachers review the AI output and decide the final marks.

## Stack

- **Backend:** Python, FastAPI, SQLite via SQLAlchemy
- **Frontend:** React (Vite), including a landing page
- **AI:** Amazon Bedrock, using the **Converse API** (`bedrock-runtime` client)
- **Storage:** S3 (uploaded files, e.g. answer sheets)
- **Deployment:** FastAPI wrapped with **Mangum** → AWS Lambda → API Gateway

## Layout

```
backend/    FastAPI app, models, routes, Bedrock/S3 helpers, Mangum handler
frontend/   React (Vite) app and landing page
```

Keep backend and frontend code strictly in their own folders.

## Rules

1. **No hardcoded AWS credentials or secrets.** Read config from environment variables loaded from `.env` (e.g. `AWS_REGION`, `BEDROCK_MODEL_ID`, `S3_BUCKET`). On Lambda, use the execution role. Never commit `.env`; keep a `.env.example` with placeholder values only.
2. **AI marks are never final grades.** Always label them **"AI-recommended"** everywhere: UI text, API field names (e.g. `ai_recommended_marks`), DB columns, and docs. Final marks are a separate field set by a human reviewer.
3. **Keep code simple and commented.** Prefer plain, readable code over clever abstractions. Add a short comment or docstring to each function and any non-obvious logic.

## Conventions

- Backend: one module per concern (routes, models, schemas, services). Use Pydantic schemas for request/response bodies.
- Bedrock calls go through a single helper so the model ID and prompt live in one place. Ask the model for structured JSON (marks, feedback) and validate it before saving.
- Frontend: functional components with hooks; API base URL from `VITE_API_URL`.
- SQLite is for development and simple use. Note that Lambda's filesystem is ephemeral, so persistence there needs a different approach (e.g. `/tmp` is temporary).

## Common commands

```bash
# Backend
cd backend
python -m venv venv && venv\Scripts\activate    # Windows
pip install -r requirements.txt
python seed.py                       # adds the sample AWS Shared Responsibility question
uvicorn app.main:app --reload        # set USE_MOCK_BEDROCK=true in .env to run without AWS
pip install -r requirements-dev.txt && pytest   # tests (Bedrock/S3 are mocked)

# Lambda package (see DEPLOYMENT.md)
python build_lambda.py               # builds backend/build/lambda.zip

# Frontend
cd frontend
npm install
npm run dev
```
