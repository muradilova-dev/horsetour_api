from django.contrib import admin

from .models import Booking, Category, Comment, Guide, Tour

admin.site.register([Category, Guide, Tour, Booking, Comment])
