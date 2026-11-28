"""Thin wrapper around the Amazon Bedrock Converse API.

Only this file talks to Bedrock, so the model ID, region and temperature
live in one place. Credentials are NOT set here: boto3 finds them itself
(environment variables, AWS profile, or the Lambda execution role).
"""
import os

import boto3
from dotenv import load_dotenv

load_dotenv()

TEMPERATURE = 0.1   # low = more consistent marking
MAX_TOKENS = 2000

_client = None  # created on first use so importing this file never needs AWS


def _get_client():
    """Create (once) and return the bedrock-runtime client."""
    global _client
    if _client is None:
        _client = boto3.client("bedrock-runtime", region_name=os.getenv("AWS_REGION", "us-east-1"))
    return _client


def call_model(system_prompt: str, user_prompt: str) -> str:
    """Send one prompt to the model via Converse and return its text reply."""
    model_id = os.getenv("BEDROCK_MODEL_ID")
    if not model_id:
        raise RuntimeError("BEDROCK_MODEL_ID is not set in .env")

    response = _get_client().converse(
        modelId=model_id,
        system=[{"text": system_prompt}],
        messages=[{"role": "user", "content": [{"text": user_prompt}]}],
        inferenceConfig={"temperature": TEMPERATURE, "maxTokens": MAX_TOKENS},
    )
    # The reply text is in the first content block of the output message
    return response["output"]["message"]["content"][0]["text"]
