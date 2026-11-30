from datetime import date

from django.db.models import Count
from drf_spectacular.utils import OpenApiParameter, extend_schema
from rest_framework import mixins, viewsets
from rest_framework.decorators import action
from rest_framework.exceptions import PermissionDenied, ValidationError
from rest_framework.generics import ListAPIView
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from .models import Booking, Category, Tour
from .serializers import (
    BookingSerializer, CategorySerializer, CommentSerializer,
    TourDetailSerializer, TourListSerializer,
)
from .services import fetch_weather


class CategoryListView(ListAPIView):
    queryset = Category.objects.all()
    serializer_class = CategorySerializer
    pagination_class = None


class TourViewSet(viewsets.ReadOnlyModelViewSet):
    """Туры: список (LIST) и подробная информация (DETAIL)."""

    def get_queryset(self):
        qs = (
            Tour.objects.filter(is_active=True)
            .select_related("category")
            .annotate(comments_count=Count("comments", distinct=True))
        )
        category = self.request.query_params.get("category")
        if category:
            if not category.isdigit():
                raise ValidationError({"category": "Должен быть числовой id категории."})
            qs = qs.filter(category_id=int(category))
        search = self.request.query_params.get("search")
        if search:
            qs = qs.filter(title__icontains=search)
        return qs

    def get_serializer_class(self):
        return TourDetailSerializer if self.action == "retrieve" else TourListSerializer

    @extend_schema(
        parameters=[
            OpenApiParameter("category", int, description="id категории"),
            OpenApiParameter("search", str, description="поиск по названию"),
        ]
    )
    def list(self, request, *args, **kwargs):
        return super().list(request, *args, **kwargs)

    @action(detail=True, methods=["get"])
    def weather(self, request, pk=None):
        """Текущая погода в месте тура (внешний сервис, возможны ошибки 502 и 504)."""
        tour = self.get_object()
        return Response({"tour": tour.id, **fetch_weather(tour.lat, tour.lon)})

    @action(detail=True, methods=["post"], permission_classes=[IsAuthenticated],
            serializer_class=CommentSerializer)
    def comments(self, request, pk=None):
        """Оставить комментарий. Только если пользователь уже был на этом туре."""
        tour = self.get_object()
        was_there = Booking.objects.filter(
            user=request.user, tour=tour, date__lte=date.today()
        ).exists()
        if not was_there:
            raise PermissionDenied("Комментировать можно только туры, на которых вы были.")
        serializer = CommentSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        serializer.save(user=request.user, tour=tour)
        return Response(serializer.data, status=201)


class BookingViewSet(mixins.CreateModelMixin, mixins.ListModelMixin,
                     mixins.RetrieveModelMixin, mixins.DestroyModelMixin,
                     viewsets.GenericViewSet):
    serializer_class = BookingSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        return Booking.objects.filter(user=self.request.user).select_related("tour")

    def perform_create(self, serializer):
        serializer.save(user=self.request.user)
