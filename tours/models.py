from django.conf import settings
from django.db import models


class Category(models.Model):
    """Категория тура: конный, пеший, мото."""
    name = models.CharField("Название", max_length=50, unique=True)

    class Meta:
        verbose_name = "Категория"
        verbose_name_plural = "Категории"
        ordering = ["id"]

    def __str__(self):
        return self.name


class Guide(models.Model):
    """Профиль гида. Связь 1 к 1 с пользователем."""
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="guide_profile"
    )
    phone = models.CharField("Телефон", max_length=30, blank=True)
    bio = models.TextField("О себе", blank=True)

    def __str__(self):
        return self.user.get_full_name() or self.user.username


class Tour(models.Model):
    """Тур. Категория: 1 ко многим, гиды: многие ко многим."""
    title = models.CharField("Название", max_length=120)
    description = models.TextField("Описание", blank=True)
    price = models.DecimalField("Цена, сом", max_digits=10, decimal_places=2)
    duration_hours = models.PositiveSmallIntegerField("Длительность, ч", default=2)
    category = models.ForeignKey(Category, on_delete=models.PROTECT, related_name="tours")
    guides = models.ManyToManyField(Guide, related_name="tours", blank=True)
    lat = models.FloatField("Широта", default=42.65)
    lon = models.FloatField("Долгота", default=74.60)
    is_active = models.BooleanField("Активен", default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["id"]

    def __str__(self):
        return self.title


class Booking(models.Model):
    """Покупка тура. Один человек - один тур на конкретные дату и время."""
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="bookings")
    tour = models.ForeignKey(Tour, on_delete=models.CASCADE, related_name="bookings")
    date = models.DateField("Дата")
    time = models.TimeField("Время")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at", "-id"]
        constraints = [
            models.UniqueConstraint(fields=["user", "date", "time"], name="unique_user_date_time"),
        ]

    def __str__(self):
        return f"{self.user} -> {self.tour} ({self.date} {self.time})"


class Comment(models.Model):
    """Комментарий к туру. Можно оставлять несколько."""
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="comments")
    tour = models.ForeignKey(Tour, on_delete=models.CASCADE, related_name="comments")
    text = models.TextField("Текст", max_length=1000)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at", "-id"]
