from datetime import date, timedelta, time

from django.contrib.auth.models import User
from django.core.management.base import BaseCommand

from tours.models import Booking, Category, Comment, Guide, Tour


class Command(BaseCommand):
    help = "Заполнить базу демонстрационными данными"

    def handle(self, *args, **opts):
        horse, _ = Category.objects.get_or_create(name="Конный")
        walk, _ = Category.objects.get_or_create(name="Пеший")
        moto, _ = Category.objects.get_or_create(name="Мото")

        g1 = self._guide("bakyt", "Бакыт", "Асанов", "+996 555 100 200")
        g2 = self._guide("aijan", "Айжан", "Токтогулова", "+996 555 300 400")

        data = [
            ("Сон-Куль верхом", "Три дня по джайлоо на лошадях.", 6500, 72, horse, 41.83, 75.12, [g1]),
            ("Ала-Арча: ущелье", "Пеший маршрут к водопаду Ак-Сай.", 1800, 6, walk, 42.55, 74.49, [g2]),
            ("Иссык-Куль по северному берегу", "Мото-тур с остановками у пляжей.", 4200, 10, moto, 42.65, 77.08, [g1, g2]),
            ("Чон-Кемин: конная прогулка", "Закат в долине на лошадях.", 2500, 4, horse, 42.77, 75.95, [g1]),
            ("Башня Бурана", "Лёгкая пешая экскурсия.", 900, 3, walk, 42.74, 75.25, [g2]),
            ("Кель-Суу", "Мото-экспедиция к озеру.", 7800, 48, moto, 40.84, 78.40, [g1]),
            ("Конный маршрут Тоо-Ашуу", "Горный перевал на лошадях.", 3100, 5, horse, 42.57, 73.82, [g2]),
        ]
        for title, desc, price, hours, cat, lat, lon, guides in data:
            tour, _ = Tour.objects.get_or_create(
                title=title,
                defaults=dict(description=desc, price=price, duration_hours=hours,
                              category=cat, lat=lat, lon=lon),
            )
            tour.guides.set(guides)

        user, _ = User.objects.get_or_create(username="ramina")
        user.set_password("test12345")
        user.save()
        tour1 = Tour.objects.get(title="Сон-Куль верхом")
        tour2 = Tour.objects.get(title="Ала-Арча: ущелье")
        Booking.objects.get_or_create(user=user, tour=tour1, date=date.today() - timedelta(days=10), time=time(9, 0))
        Booking.objects.get_or_create(user=user, tour=tour2, date=date.today() + timedelta(days=5), time=time(10, 0))
        if not Comment.objects.exists():
            Comment.objects.create(user=user, tour=tour1, text="Очень красиво, лошади спокойные.")
            Comment.objects.create(user=user, tour=tour1, text="Гид Бакыт всё подробно рассказал.")
        self.stdout.write(self.style.SUCCESS("Готово. Пользователь: ramina / test12345"))

    def _guide(self, username, first, last, phone):
        u, _ = User.objects.get_or_create(username=username, defaults=dict(first_name=first, last_name=last))
        g, _ = Guide.objects.get_or_create(user=u, defaults=dict(phone=phone))
        return g
