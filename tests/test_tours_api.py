"""Тесты Horse Tour API: позитивные (P), негативные (N) и обработка ошибок (E)."""
from datetime import date, time, timedelta
from unittest.mock import patch

import pytest

from tours.exceptions import UpstreamServiceError, UpstreamTimeout
from tours.models import Booking, Comment

pytestmark = pytest.mark.django_db


# ---------------------------------------------------------------- LIST / DETAIL (позитивные)
def test_p01_tour_list_ok(client, many_tours):
    """P01. LIST: GET /api/tours/ возвращает 200 и первую страницу (5 из 7)."""
    r = client.get("/api/tours/")
    assert r.status_code == 200
    assert r.data["count"] == 7
    assert len(r.data["results"]) == 5


def test_p02_tour_list_second_page(client, many_tours):
    """P02. LIST: вторая страница ?page=2 содержит оставшиеся 2 тура."""
    r = client.get("/api/tours/?page=2")
    assert r.status_code == 200
    assert len(r.data["results"]) == 2


def test_p03_tour_list_filter_by_category(client, many_tours, categories):
    """P03. LIST: фильтр ?category=<id> отдаёт только туры этой категории."""
    r = client.get(f"/api/tours/?category={categories['Пеший'].id}")
    assert r.status_code == 200
    assert r.data["count"] == 3
    assert all(t["category"] == "Пеший" for t in r.data["results"])


def test_p04_tour_list_search(client, many_tours):
    """P04. LIST: поиск ?search=Тур 3 находит нужный тур."""
    r = client.get("/api/tours/?search=Тур 3")
    assert r.status_code == 200
    assert r.data["count"] == 1


def test_p05_tour_list_has_expected_fields(client, tour):
    """P05. LIST: в элементе списка есть id, title, category, price, comments_count."""
    item = client.get("/api/tours/").data["results"][0]
    assert {"id", "title", "category", "price", "duration_hours", "comments_count"} <= set(item)


def test_p06_tour_detail_ok(client, tour):
    """P06. DETAIL: GET /api/tours/<id>/ возвращает 200, категорию, гидов и комментарии."""
    r = client.get(f"/api/tours/{tour.id}/")
    assert r.status_code == 200
    assert r.data["title"] == "Сон-Куль верхом"
    assert r.data["category"]["name"] == "Конный"
    assert r.data["guides"][0]["name"] == "Бакыт Асанов"
    assert r.data["comments"] == []


def test_p07_inactive_tour_not_in_list(client, tour):
    """P07. LIST: неактивный тур не показывается в списке."""
    tour.is_active = False
    tour.save()
    assert client.get("/api/tours/").data["count"] == 0


def test_p08_category_list_ok(client, categories):
    """P08. LIST: GET /api/categories/ возвращает 3 категории (конный, пеший, мото)."""
    r = client.get("/api/categories/")
    assert r.status_code == 200
    assert [c["name"] for c in r.data] == ["Конный", "Пеший", "Мото"]


def test_p09_weather_ok(client, tour):
    """P09. Погода: при ответе внешнего сервиса возвращается 200 и температура."""
    with patch("tours.views.fetch_weather", return_value={"temperature": 12.5, "windspeed": 3.1}):
        r = client.get(f"/api/tours/{tour.id}/weather/")
    assert r.status_code == 200
    assert r.data["temperature"] == 12.5


# ---------------------------------------------------------------- Бронирование (позитивные)
def test_p10_booking_create_ok(auth_client, tour, future_date):
    """P10. Покупка тура: POST /api/bookings/ с верными данными -> 201."""
    r = auth_client.post("/api/bookings/", {"tour": tour.id, "date": future_date, "time": "10:00"})
    assert r.status_code == 201
    assert r.data["tour_title"] == "Сон-Куль верхом"
    assert Booking.objects.count() == 1


def test_p11_booking_list_only_own(auth_client, other_user, user, tour, future_date):
    """P11. LIST: в /api/bookings/ видны только свои покупки."""
    Booking.objects.create(user=user, tour=tour, date=future_date, time=time(10, 0))
    Booking.objects.create(user=other_user, tour=tour, date=future_date, time=time(11, 0))
    r = auth_client.get("/api/bookings/")
    assert r.status_code == 200
    assert r.data["count"] == 1


def test_p12_booking_detail_ok(auth_client, user, tour, future_date):
    """P12. DETAIL: GET /api/bookings/<id>/ возвращает свою покупку."""
    b = Booking.objects.create(user=user, tour=tour, date=future_date, time=time(10, 0))
    r = auth_client.get(f"/api/bookings/{b.id}/")
    assert r.status_code == 200
    assert r.data["id"] == b.id


def test_p13_same_time_different_day_allowed(auth_client, tour):
    """P13. Одно и то же время, но в разные дни - можно купить два тура."""
    d1 = (date.today() + timedelta(days=2)).isoformat()
    d2 = (date.today() + timedelta(days=3)).isoformat()
    assert auth_client.post("/api/bookings/", {"tour": tour.id, "date": d1, "time": "10:00"}).status_code == 201
    assert auth_client.post("/api/bookings/", {"tour": tour.id, "date": d2, "time": "10:00"}).status_code == 201


def test_p14_booking_delete_ok(auth_client, user, tour, future_date):
    """P14. Отмена покупки: DELETE /api/bookings/<id>/ -> 204."""
    b = Booking.objects.create(user=user, tour=tour, date=future_date, time=time(10, 0))
    assert auth_client.delete(f"/api/bookings/{b.id}/").status_code == 204
    assert Booking.objects.count() == 0


def test_p15_comment_after_visit_ok(auth_client, tour, visited_booking):
    """P15. Комментарий к туру, где пользователь был -> 201."""
    r = auth_client.post(f"/api/tours/{tour.id}/comments/", {"text": "Отличный тур!"})
    assert r.status_code == 201
    assert r.data["author"] == "ramina"


def test_p16_several_comments_allowed(auth_client, tour, visited_booking):
    """P16. Можно оставить несколько комментариев к одному туру."""
    for text in ("Первый", "Второй", "Третий"):
        assert auth_client.post(f"/api/tours/{tour.id}/comments/", {"text": text}).status_code == 201
    assert Comment.objects.filter(tour=tour).count() == 3


# ---------------------------------------------------------------- Негативные: данные
def test_n01_booking_duplicate_slot(auth_client, user, tour, future_date):
    """N01. Второй тур на ту же дату и время у того же человека -> 400."""
    Booking.objects.create(user=user, tour=tour, date=future_date, time=time(10, 0))
    r = auth_client.post("/api/bookings/", {"tour": tour.id, "date": future_date, "time": "10:00"})
    assert r.status_code == 400
    assert r.data["error"]["code"] == "bad_request"


def test_n02_booking_past_date(auth_client, tour):
    """N02. Покупка тура на прошедшую дату -> 400."""
    past = (date.today() - timedelta(days=1)).isoformat()
    r = auth_client.post("/api/bookings/", {"tour": tour.id, "date": past, "time": "10:00"})
    assert r.status_code == 400
    assert "date" in r.data["error"]["details"]


def test_n03_booking_missing_fields(auth_client):
    """N03. Пустое тело запроса -> 400 с перечнем обязательных полей."""
    r = auth_client.post("/api/bookings/", {})
    assert r.status_code == 400
    assert {"tour", "date", "time"} <= set(r.data["error"]["details"])


def test_n04_booking_bad_time_format(auth_client, tour, future_date):
    """N04. Неверный формат времени ("25:99") -> 400."""
    r = auth_client.post("/api/bookings/", {"tour": tour.id, "date": future_date, "time": "25:99"})
    assert r.status_code == 400
    assert "time" in r.data["error"]["details"]


def test_n05_booking_bad_date_format(auth_client, tour):
    """N05. Неверный формат даты ("31-02-2026") -> 400."""
    r = auth_client.post("/api/bookings/", {"tour": tour.id, "date": "31-02-2026", "time": "10:00"})
    assert r.status_code == 400


def test_n06_booking_unknown_tour(auth_client, future_date):
    """N06. Покупка несуществующего тура (id=9999) -> 400."""
    r = auth_client.post("/api/bookings/", {"tour": 9999, "date": future_date, "time": "10:00"})
    assert r.status_code == 400
    assert "tour" in r.data["error"]["details"]


def test_n07_booking_inactive_tour(auth_client, tour, future_date):
    """N07. Покупка неактивного тура -> 400."""
    tour.is_active = False
    tour.save()
    r = auth_client.post("/api/bookings/", {"tour": tour.id, "date": future_date, "time": "10:00"})
    assert r.status_code == 400


def test_n08_comment_empty_text(auth_client, tour, visited_booking):
    """N08. Пустой комментарий -> 400."""
    r = auth_client.post(f"/api/tours/{tour.id}/comments/", {"text": ""})
    assert r.status_code == 400
    assert "text" in r.data["error"]["details"]


def test_n09_comment_too_long(auth_client, tour, visited_booking):
    """N09. Комментарий длиннее 1000 символов -> 400."""
    r = auth_client.post(f"/api/tours/{tour.id}/comments/", {"text": "а" * 1001})
    assert r.status_code == 400


def test_n10_list_filter_not_a_number(client, tour):
    """N10. Фильтр ?category=abc (не число) -> 400."""
    r = client.get("/api/tours/?category=abc")
    assert r.status_code == 400
    assert "category" in r.data["error"]["details"]


def test_n11_invalid_json_body(auth_client, tour):
    """N11. Битый JSON в теле запроса -> 400."""
    r = auth_client.post("/api/bookings/", data="{not json", content_type="application/json")
    assert r.status_code == 400


# ---------------------------------------------------------------- Ошибки доступа и 404/405
def test_e01_booking_requires_auth(client, tour, future_date):
    """E01. Без авторизации POST /api/bookings/ -> 401."""
    r = client.post("/api/bookings/", {"tour": tour.id, "date": future_date, "time": "10:00"})
    assert r.status_code == 401
    assert r.data["error"]["code"] == "not_authenticated"


def test_e02_booking_list_requires_auth(client):
    """E02. Без авторизации GET /api/bookings/ -> 401."""
    assert client.get("/api/bookings/").status_code == 401


def test_e03_comment_requires_auth(client, tour):
    """E03. Без авторизации комментарий отправить нельзя -> 401."""
    assert client.post(f"/api/tours/{tour.id}/comments/", {"text": "Привет"}).status_code == 401


def test_e04_comment_without_visit(auth_client, tour):
    """E04. Комментарий к туру, где не был -> 403."""
    r = auth_client.post(f"/api/tours/{tour.id}/comments/", {"text": "Не был, но скажу"})
    assert r.status_code == 403
    assert r.data["error"]["code"] == "forbidden"


def test_e05_comment_future_booking_not_enough(auth_client, user, tour, future_date):
    """E05. Если тур куплен, но ещё не состоялся - комментарий запрещён (403)."""
    Booking.objects.create(user=user, tour=tour, date=future_date, time=time(10, 0))
    assert auth_client.post(f"/api/tours/{tour.id}/comments/", {"text": "Рано"}).status_code == 403


def test_e06_tour_detail_404(client):
    """E06. DETAIL: несуществующий тур -> 404 в едином формате."""
    r = client.get("/api/tours/9999/")
    assert r.status_code == 404
    assert r.data["error"]["code"] == "not_found"


def test_e07_tour_detail_bad_id(client):
    """E07. DETAIL: id не число (/api/tours/abc/) -> 404."""
    assert client.get("/api/tours/abc/").status_code == 404


def test_e08_inactive_tour_detail_404(client, tour):
    """E08. DETAIL: неактивный тур недоступен -> 404."""
    tour.is_active = False
    tour.save()
    assert client.get(f"/api/tours/{tour.id}/").status_code == 404


def test_e09_unknown_url_json_404(client):
    """E09. Несуществующий адрес /api/nothing/ -> 404 в формате JSON."""
    r = client.get("/api/nothing/")
    assert r.status_code == 404
    assert r.json()["error"]["status"] == 404


def test_e10_invalid_page_404(client, many_tours):
    """E10. LIST: страница за пределами диапазона (?page=99) -> 404."""
    assert client.get("/api/tours/?page=99").status_code == 404


def test_e11_other_user_booking_404(auth_client, other_user, tour, future_date):
    """E11. Чужая покупка по id недоступна -> 404."""
    b = Booking.objects.create(user=other_user, tour=tour, date=future_date, time=time(10, 0))
    assert auth_client.get(f"/api/bookings/{b.id}/").status_code == 404
    assert auth_client.delete(f"/api/bookings/{b.id}/").status_code == 404


def test_e12_method_not_allowed(client, tour):
    """E12. DELETE /api/tours/<id>/ -> 405 (туры только для чтения)."""
    r = client.delete(f"/api/tours/{tour.id}/")
    assert r.status_code == 405
    assert r.data["error"]["code"] == "method_not_allowed"


def test_e13_booking_put_not_allowed(auth_client, user, tour, future_date):
    """E13. PUT /api/bookings/<id>/ -> 405 (изменение не предусмотрено)."""
    b = Booking.objects.create(user=user, tour=tour, date=future_date, time=time(10, 0))
    assert auth_client.put(f"/api/bookings/{b.id}/", {}).status_code == 405


# ---------------------------------------------------------------- Серверные ошибки (5xx)
def test_e14_weather_upstream_502(client, tour):
    """E14. Внешний сервис погоды недоступен -> 502 Bad Gateway."""
    with patch("tours.views.fetch_weather", side_effect=UpstreamServiceError()):
        r = client.get(f"/api/tours/{tour.id}/weather/")
    assert r.status_code == 502
    assert r.data["error"]["code"] == "bad_gateway"


def test_e15_weather_timeout_504(client, tour):
    """E15. Внешний сервис не ответил вовремя -> 504 Gateway Timeout."""
    with patch("tours.views.fetch_weather", side_effect=UpstreamTimeout()):
        r = client.get(f"/api/tours/{tour.id}/weather/")
    assert r.status_code == 504
    assert r.data["error"]["code"] == "gateway_timeout"


def test_e16_weather_unexpected_error_500(client, tour):
    """E16. Неожиданное исключение в коде -> аккуратный 500 в JSON, без трейсбека."""
    with patch("tours.views.fetch_weather", side_effect=RuntimeError("boom")):
        r = client.get(f"/api/tours/{tour.id}/weather/")
    assert r.status_code == 500
    assert r.data["error"]["code"] == "server_error"
    assert "boom" not in str(r.data)


def test_e17_weather_real_connection_error(client, tour, settings):
    """E17. Реальный сбой соединения (порт закрыт) превращается в 502."""
    settings.WEATHER_API_URL = "http://127.0.0.1:9/forecast"
    r = client.get(f"/api/tours/{tour.id}/weather/")
    assert r.status_code == 502


def test_e18_weather_upstream_http_error_502(client, tour):
    """E18. Сервис погоды ответил 503 -> наш API отдаёт 502."""
    import urllib.error
    err = urllib.error.HTTPError("http://x", 503, "Service Unavailable", {}, None)
    with patch("urllib.request.urlopen", side_effect=err):
        r = client.get(f"/api/tours/{tour.id}/weather/")
    assert r.status_code == 502


def test_e19_weather_socket_timeout_504(client, tour):
    """E19. Таймаут сокета при запросе к сервису погоды -> 504."""
    import socket
    with patch("urllib.request.urlopen", side_effect=socket.timeout()):
        r = client.get(f"/api/tours/{tour.id}/weather/")
    assert r.status_code == 504


def test_e20_weather_unknown_tour_404(client):
    """E20. Погода для несуществующего тура -> 404 (до обращения к внешнему сервису)."""
    assert client.get("/api/tours/9999/weather/").status_code == 404
