"""Единый формат ошибок: {"error": {"status", "code", "message", "details"}}."""
import logging

from django.http import JsonResponse
from rest_framework.exceptions import ValidationError
from rest_framework.response import Response
from rest_framework.views import exception_handler

logger = logging.getLogger(__name__)

CODES = {
    400: "bad_request",
    401: "not_authenticated",
    403: "forbidden",
    404: "not_found",
    405: "method_not_allowed",
    415: "unsupported_media_type",
    429: "throttled",
    500: "server_error",
    502: "bad_gateway",
    504: "gateway_timeout",
}


def build_error(status_code, message, details=None):
    body = {
        "status": status_code,
        "code": CODES.get(status_code, "error"),
        "message": message,
    }
    if details is not None:
        body["details"] = details
    return {"error": body}


def custom_exception_handler(exc, context):
    response = exception_handler(exc, context)

    if response is None:
        # Необработанное исключение: пишем в лог, клиенту отдаём аккуратный 500
        logger.exception("Unhandled error in %s", context.get("view"))
        return Response(
            build_error(500, "Внутренняя ошибка сервера. Попробуйте позже."),
            status=500,
        )

    if isinstance(exc, ValidationError):
        response.data = build_error(response.status_code, "Некорректные данные", response.data)
    else:
        detail = response.data.get("detail", "Ошибка") if isinstance(response.data, dict) else response.data
        response.data = build_error(response.status_code, str(detail))
    return response


def not_found(request, exception=None):
    return JsonResponse(build_error(404, "Страница или ресурс не найдены."), status=404)


def server_error(request):
    return JsonResponse(build_error(500, "Внутренняя ошибка сервера."), status=500)
