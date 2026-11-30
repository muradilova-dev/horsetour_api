from rest_framework import status
from rest_framework.exceptions import APIException


class UpstreamServiceError(APIException):
    """Внешний сервис вернул ошибку или недоступен -> 502 Bad Gateway."""
    status_code = status.HTTP_502_BAD_GATEWAY
    default_detail = "Внешний сервис недоступен или вернул ошибку."
    default_code = "bad_gateway"


class UpstreamTimeout(APIException):
    """Внешний сервис не ответил вовремя -> 504 Gateway Timeout."""
    status_code = status.HTTP_504_GATEWAY_TIMEOUT
    default_detail = "Внешний сервис не ответил вовремя."
    default_code = "gateway_timeout"
