"""Uniform error envelope for the public API.

Every DRF-raised error (404, 405, validation, ...) leaves the API as
``{"error": {"message", "code", "type"}}`` — the same vocabulary the LLM
gateway uses, so integrators deal with one error shape across the platform.
Unmatched API paths are covered by the root ``handler404``; unhandled
exceptions fall through to ``handler500`` (both in ``api.views``).
"""
from rest_framework.views import exception_handler as drf_exception_handler

_ERROR_TYPES = {
    400: "invalid_request_error",
    401: "authentication_error",
    403: "permission_error",
    404: "not_found_error",
    405: "invalid_request_error",
}


def public_exception_handler(exc, context):
    response = drf_exception_handler(exc, context)
    if response is None:
        return None  # unhandled -> Django 500; handler500 covers /api/ paths.

    data = response.data
    if isinstance(data, dict) and "detail" in data:
        message = str(data["detail"])
        code = getattr(data["detail"], "code", "") or "error"
    elif isinstance(data, dict):
        message = "; ".join(f"{key}: {value}" for key, value in data.items())
        code = "invalid_request"
    else:
        message = str(data)
        code = "invalid_request"

    response.data = {
        "error": {
            "message": message,
            "code": code,
            "type": _ERROR_TYPES.get(response.status_code, "api_error"),
        }
    }
    return response
