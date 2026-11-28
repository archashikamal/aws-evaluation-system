# AnswerLens: AI-Based Descriptive Answer Evaluation and Feedback System

Students write (or upload) descriptive answers to questions. The system uses **Amazon Bedrock** to check each answer against a rubric of key concepts and produces feedback. A teacher then reviews the result and sets the final marks.

> **Marks produced by the AI are always "AI-recommended", never final grades.** The final grade is a separate value set by a human reviewer.

## Architecture

```mermaid
flowchart LR
    User["Student / Teacher<br/>(browser)"]
    Web["S3 static website<br/>React (Vite) build"]
    APIGW["API Gateway<br/>HTTP API, {proxy+}"]
    Lambda["Lambda<br/>FastAPI + Mangum"]
    Bedrock["Amazon Bedrock<br/>Converse API"]
    Uploads[("S3 uploads bucket<br/>answer files")]
    DB[("SQLite<br/>local file, or /tmp on Lambda")]

    User -->|loads app| Web
    User -->|API calls, CORS| APIGW
    APIGW --> Lambda
    Lambda -->|evaluate answer| Bedrock
    Lambda -->|store uploaded file| Uploads
    Lambda -->|read / write| DB
```

**Evaluation flow:** the student submits an answer (text, or a PDF/DOCX/TXT file) → the backend stores it (an uploaded file, or the typed text as a `.txt` object, is also archived in S3) → on evaluation it builds a prompt from the question, rubric concepts and answer, with the answer wrapped in delimiters and treated as data only (prompt-injection resistance) → Bedrock returns JSON, which is validated (one retry on bad JSON) → the **total is recomputed in code** and capped at the maximum marks → the result is saved as an AI-recommended evaluation → a teacher accepts or overrides it.

Empty, very short and obviously off-topic answers are scored 0 without calling the model.

## Project structure

```
backend/
  app/
    main.py, database.py, models.py, schemas.py
    routers/    questions, submissions, evaluations, dashboard
    services/   bedrock_service, evaluator, s3_service, text_extractor
  tests/        pytest suite (Bedrock and S3 mocked)
  scripts/      check_bedrock.py: quick test that Bedrock access works
  seed.py       adds the sample "AWS Shared Responsibility" question
  lambda_handler.py   Mangum entry point for AWS Lambda
  build_lambda.py     builds build/lambda.zip
frontend/
  src/pages/    Landing, Questions, Answer, Dashboard, Evaluator
  src/api.js    Axios instance (VITE_API_URL)
docs/DOCUMENTATION.md   detailed documentation of every file and the evaluation logic
DEPLOYMENT.md   AWS deployment steps
```

## Local setup

Requirements: Python 3.12+, Node.js 20+.

**Backend**

```bash
cd backend
python -m venv venv
venv\Scripts\activate            # macOS/Linux: source venv/bin/activate
pip install -r requirements.txt
copy .env.example .env           # macOS/Linux: cp .env.example .env  (then edit it)
python seed.py                   # adds the sample question
uvicorn app.main:app --reload    # http://localhost:8000  (docs at /docs)
```

To try the app **without AWS**, set `USE_MOCK_BEDROCK=true` in `backend/.env`. The mock returns fake keyword-based marks. It is only for trying the app, not a test of marking quality.

**Frontend**

```bash
cd frontend
copy .env.example .env           # macOS/Linux: cp .env.example .env
npm install
npm run dev                      # http://localhost:5173
```

Open http://localhost:5173, choose **Questions**, answer the sample question, then look at **Dashboard** (your history) and **Evaluator** (review marks). There is no login: the student ID you type is kept in your browser's localStorage.

**Tests**

```bash
cd backend
pip install -r requirements-dev.txt
pytest
```

**Check Bedrock access** (optional, needs AWS credentials and `BEDROCK_MODEL_ID`)

```bash
cd backend
python scripts/check_bedrock.py
```

## Environment variables

Never commit `.env`. On Lambda, set these in the function configuration and use the IAM role for AWS access; **no AWS keys belong in code or `.env` in production**.

**Backend (`backend/.env`)**

| Variable | Purpose | Default |
|---|---|---|
| `DATABASE_URL` | SQLAlchemy database URL | `sqlite:///./evaluation.db` (`/tmp` on Lambda) |
| `CORS_ORIGINS` | Allowed browser origins, comma-separated | `http://localhost:5173` |
| `AWS_REGION` | Region for Bedrock and S3 (set automatically on Lambda) | `us-east-1` |
| `BEDROCK_MODEL_ID` | Bedrock model (or inference profile) ID | none, required unless mocking |
| `S3_BUCKET` | Bucket that archives uploaded files and typed answers | none; without it answers are still saved, but nothing is stored in S3 |
| `USE_MOCK_BEDROCK` | `true` returns fake results without calling AWS | `false` |
| `SEED_DEMO_DATA` | Lambda only: add the sample question on cold start | off |

For local AWS access, use the normal AWS credential sources (`aws configure`, `AWS_PROFILE`, or the standard `AWS_ACCESS_KEY_ID` variables in your own shell), not code.

**Frontend (`frontend/.env`)**

| Variable | Purpose | Default |
|---|---|---|
| `VITE_API_URL` | Backend base URL, read at build time | `http://localhost:8000` |

## API overview

| Method and path | Purpose |
|---|---|
| `GET /health` | Health check |
| `GET /questions`, `GET /questions/{id}`, `POST /questions` | Question bank |
| `POST /submissions` | Submit an answer (JSON text, or multipart with a file) |
| `POST /evaluations/{submission_id}` | Run the AI evaluation (AI-recommended marks) |
| `GET /evaluations`, `GET /evaluations/{id}` | List / fetch evaluations |
| `PUT /evaluations/{id}/review` | Reviewer sets final marks and a comment |
| `GET /dashboard/student/{student_id}` | History, average concept coverage, most-missed concepts |

## Documentation

See [docs/DOCUMENTATION.md](docs/DOCUMENTATION.md) for what every file does, the evaluation logic, the database model and the full API reference.

## Deployment

See [DEPLOYMENT.md](DEPLOYMENT.md) for Lambda (IAM role, timeout, env vars), the API Gateway HTTP API with `{proxy+}` and CORS, and hosting the React build on S3. Build the Lambda package with `python build_lambda.py`.

## Limitations

- **SQLite on Lambda is not durable.** Lambda's disk is read-only except `/tmp`, which is erased when the container is replaced, and each concurrent container has its own database. For a demo use the local setup, or `/tmp` with `SEED_DEMO_DATA=true` and reserved concurrency of 1, and accept that data will disappear. Use RDS/Aurora/DynamoDB for anything real.
- **30-second request limit.** API Gateway HTTP APIs cut requests off at 30 s, so a slow Bedrock evaluation can fail with 503/504.
- **Upload size on Lambda is about 4 MB** (6 MB request limit, base64 overhead), below the app's 5 MB limit.
- **No authentication.** The student ID is just a name typed into the browser, and anyone can open the Evaluator page and set final marks. Do not use it with real student data as is.
- **Scanned PDFs and images** are not supported (no OCR); the user is asked to type the answer.
- **Off-topic detection is a simple keyword check.** An answer using only synonyms of the rubric words could be scored 0 without the model being asked; teachers should review low marks.
- **AI marking is a recommendation.** Models can misjudge answers, and prompt-injection defences reduce but do not eliminate the risk. Real-model behaviour has not been evaluated in this repo: the tests mock Bedrock.
- **Mock mode** is crude keyword matching, not a stand-in for real marking quality.
- The AWS deployment steps have not been run end to end against a live account.
- Static-website hosting on S3 is HTTP-only and needs a public bucket.

## Future work

- Real authentication and roles (for example Amazon Cognito), with students limited to their own data and teachers to the Evaluator.
- A durable database (Aurora Serverless / RDS, or DynamoDB) and proper migrations (Alembic).
- Asynchronous evaluation (SQS or Step Functions) so slow evaluations don't hit the 30 s limit, with progress shown in the UI.
- CloudFront in front of the S3 site for HTTPS and a private bucket; pre-signed S3 URLs for large uploads.
- OCR for scanned answers (Amazon Textract).
- A teacher UI to author questions, rubrics and reference answers, and optional AI-assisted rubric drafting.
- Evaluate marking quality against teacher-graded samples, and add moderation across multiple reviewers.
- Infrastructure as code (AWS SAM or CDK), CI for tests and builds, rate limiting and usage monitoring.
