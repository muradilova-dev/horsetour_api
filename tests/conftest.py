from datetime import date, time, timedelta

import pytest
from django.contrib.auth.models import User
from rest_framework.test import APIClient

from tours.models import Booking, Category, Guide, Tour


# --- Отчёт: описание теста (docstring) попадает в HTML-отчёт pytest-html и в junit.xml ---
def pytest_html_results_table_header(cells):
    cells.insert(2, "<th>Описание</th>")


def pytest_html_results_table_row(report, cells):
    cells.insert(2, f"<td>{getattr(report, 'description', '')}</td>")


@pytest.hookimpl(hookwrapper=True)
def pytest_runtest_makereport(item, call):
    outcome = yield
    report = outcome.get_result()
    report.description = (item.function.__doc__ or "").strip()


@pytest.fixture(autouse=True)
def _description(request, record_property):
    record_property("description", (request.function.__doc__ or "").strip())


# --- Данные ---
@pytest.fixture
def client():
    return APIClient()


@pytest.fixture
def user(db):
    return User.objects.create_user("ramina", password="pass12345")


@pytest.fixture
def other_user(db):
    return User.objects.create_user("aibek", password="pass12345")


@pytest.fixture
def auth_client(user):
    c = APIClient()
    c.force_authenticate(user)
    return c


@pytest.fixture
def categories(db):
    return {n: Category.objects.create(name=n) for n in ("Конный", "Пеший", "Мото")}


@pytest.fixture
def tour(categories):
    g_user = User.objects.create_user("guide1", first_name="Бакыт", last_name="Асанов")
    guide = Guide.objects.create(user=g_user, phone="+996 555 000 111")
    t = Tour.objects.create(title="Сон-Куль верхом", description="Описание", price=6500,
                            duration_hours=72, category=categories["Конный"])
    t.guides.add(guide)
    return t


@pytest.fixture
def many_tours(categories):
    return [
        Tour.objects.create(title=f"Тур {i}", price=1000 + i, category=categories["Пеший" if i % 2 else "Конный"])
        for i in range(7)
    ]


@pytest.fixture
def future_date():
    return (date.today() + timedelta(days=3)).isoformat()


@pytest.fixture
def visited_booking(user, tour):
    return Booking.objects.create(user=user, tour=tour, date=date.today() - timedelta(days=2), time=time(9, 0))
