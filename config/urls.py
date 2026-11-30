from django.contrib import admin
from django.urls import include, path

handler404 = "tours.errors.not_found"
handler500 = "tours.errors.server_error"

urlpatterns = [
    path("admin/", admin.site.urls),
    path("api/", include("tours.urls")),
]
