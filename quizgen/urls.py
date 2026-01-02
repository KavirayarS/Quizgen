from django.contrib import admin
from django.urls import path
from quizgen1 import views

from django.contrib import admin
from django.urls import path, include

urlpatterns = [
    path("", include("quizgen1.urls")),   
    path("admin/", admin.site.urls),
]
