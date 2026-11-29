"""OpenAI-format error responses: one shape for every gateway error."""
import json

from django.http import JsonResponse


def error_response(status, message, err_type="invalid_request_error", code=None):
    body = {
        "error": {
            "message": message,
            "type": err_type,
            "param": None,
            "code": code,
        }
    }
    return JsonResponse(body, status=status)


def error_body_bytes(status, message, err_type="invalid_request_error", code=None):
    """Same payload as error_response, as JSON bytes (for streaming paths)."""
    body = {
        "error": {
            "message": message,
            "type": err_type,
            "param": None,
            "code": code,
        }
    }
    return json.dumps(body).encode()
