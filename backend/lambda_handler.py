"""AWS Lambda entry point. Wraps the FastAPI app with Mangum.

Lambda handler setting:  lambda_handler.handler
Works with API Gateway HTTP API (payload format 2.0) and a {proxy+} route.
"""
import os

# Lambda's filesystem is read-only except /tmp, so keep the SQLite file there.
# It is EPHEMERAL: data is lost when Lambda replaces the container (see DEPLOYMENT.md).
# Must be set BEFORE the app is imported, because app/database.py reads it at import time.
os.environ.setdefault("DATABASE_URL", "sqlite:////tmp/evaluation.db")

from mangum import Mangum  # noqa: E402

from app.main import app  # noqa: E402  (also creates the tables)

# Optional demo convenience: add the sample question on every cold start,
# because the /tmp database starts empty.
if os.getenv("SEED_DEMO_DATA", "").strip().lower() in ("1", "true", "yes"):
    import seed

    seed.main()

# lifespan="off": FastAPI startup work (table creation) already ran at import above.
handler = Mangum(app, lifespan="off")
