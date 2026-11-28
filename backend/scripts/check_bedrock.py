"""Quick check that Bedrock access works for the configured model.

Usage (from backend/):  python scripts/check_bedrock.py
Reads AWS_REGION and BEDROCK_MODEL_ID from backend/.env.
"""
import os
import sys
import time

import boto3
from dotenv import load_dotenv

load_dotenv()

model_id = os.getenv("BEDROCK_MODEL_ID")
if not model_id:
    sys.exit("BEDROCK_MODEL_ID is not set in backend/.env")

client = boto3.client("bedrock-runtime", region_name=os.getenv("AWS_REGION", "us-east-1"))

start = time.time()
response = client.converse(
    modelId=model_id,
    messages=[{"role": "user", "content": [{"text": "Say hello in one short sentence."}]}],
    inferenceConfig={"maxTokens": 50, "temperature": 0},
)
print(response["output"]["message"]["content"][0]["text"])
print(f"({time.time() - start:.1f}s)")
