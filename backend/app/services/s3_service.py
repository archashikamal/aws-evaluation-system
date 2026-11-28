"""Upload files to S3. Bucket and region come from .env; credentials come from
boto3's normal lookup (env vars / profile / Lambda role), never from code."""
import os
import uuid

import boto3
from botocore.exceptions import BotoCoreError, ClientError
from dotenv import load_dotenv

load_dotenv()

_client = None  # created on first use so importing this file never needs AWS


class S3UploadError(Exception):
    """Raised when a file could not be stored in S3."""


def _get_client():
    global _client
    if _client is None:
        _client = boto3.client("s3", region_name=os.getenv("AWS_REGION", "us-east-1"))
    return _client


def is_configured() -> bool:
    """True when an S3 bucket name is set in the environment."""
    return bool(os.getenv("S3_BUCKET"))


def upload_file(data: bytes, filename: str, content_type: str | None = None) -> str:
    """Upload bytes to S3 under a random uuid key and return the key."""
    bucket = os.getenv("S3_BUCKET")
    if not bucket:
        raise S3UploadError("S3_BUCKET is not set")

    # uuid key avoids clashes and keeps the student's file name out of the key
    extension = os.path.splitext(filename or "")[1].lower()
    key = f"submissions/{uuid.uuid4().hex}{extension}"
    try:
        _get_client().put_object(
            Bucket=bucket, Key=key, Body=data,
            ContentType=content_type or "application/octet-stream",
        )
    except (BotoCoreError, ClientError) as e:
        raise S3UploadError(f"S3 upload failed: {e}") from e
    return key
