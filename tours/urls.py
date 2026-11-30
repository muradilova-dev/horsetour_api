from django.urls import include, path
from drf_spectacular.views import SpectacularAPIView
from rest_framework.routers import DefaultRouter

from .views import BookingViewSet, CategoryListView, TourViewSet

router = DefaultRouter()
router.register("tours", TourViewSet, basename="tour")
router.register("bookings", BookingViewSet, basename="booking")

urlpatterns = [
    path("categories/", CategoryListView.as_view(), name="category-list"),
    path("schema/", SpectacularAPIView.as_view(), name="schema"),
    path("", include(router.urls)),
]
