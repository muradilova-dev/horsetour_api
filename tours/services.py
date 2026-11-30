"""Запрос к внешнему сервису погоды с преобразованием сбоев в 502/504."""
import json
import socket
import urllib.error
import urllib.request

from django.conf import settings

from .exceptions import UpstreamServiceError, UpstreamTimeout


def fetch_weather(lat, lon):
    url = f"{settings.WEATHER_API_URL}?latitude={lat}&longitude={lon}&current_weather=true"
    try:
        with urllib.request.urlopen(url, timeout=settings.WEATHER_TIMEOUT) as resp:
            payload = json.load(resp)
    except urllib.error.HTTPError as e:
        raise UpstreamServiceError(f"Сервис погоды вернул код {e.code}.")
    except urllib.error.URLError as e:
        if isinstance(e.reason, (socket.timeout, TimeoutError)):
            raise UpstreamTimeout()
        raise UpstreamServiceError("Не удалось подключиться к сервису погоды.")
    except (socket.timeout, TimeoutError):
        raise UpstreamTimeout()
    except ValueError:
        raise UpstreamServiceError("Сервис погоды вернул некорректный ответ.")

    current = payload.get("current_weather")
    if not current:
        raise UpstreamServiceError("Сервис погоды вернул пустой ответ.")
    return {"temperature": current.get("temperature"), "windspeed": current.get("windspeed")}
