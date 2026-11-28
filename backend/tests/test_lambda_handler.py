"""Check the Mangum handler answers an API Gateway HTTP API (v2) event."""
import json

from lambda_handler import handler


def http_api_event(method, path, body=None):
    """Minimal API Gateway HTTP API payload format 2.0 event."""
    return {
        "version": "2.0",
        "routeKey": "$default",
        "rawPath": path,
        "rawQueryString": "",
        "headers": {"content-type": "application/json", "host": "example.execute-api.us-east-1.amazonaws.com"},
        "requestContext": {
            "http": {"method": method, "path": path, "protocol": "HTTP/1.1", "sourceIp": "1.2.3.4", "userAgent": "test"},
            "stage": "$default",
        },
        "body": body,
        "isBase64Encoded": False,
    }


def test_health_through_lambda_handler():
    response = handler(http_api_event("GET", "/health"), None)
    assert response["statusCode"] == 200
    assert json.loads(response["body"]) == {"status": "ok"}


def test_proxy_route_post_through_lambda_handler():
    body = json.dumps({"text": "What is S3?", "max_marks": 5})
    response = handler(http_api_event("POST", "/questions", body), None)
    assert response["statusCode"] == 201
    assert json.loads(response["body"])["text"] == "What is S3?"
