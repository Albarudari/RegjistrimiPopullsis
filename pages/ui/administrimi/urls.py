from django.urls import path
from . import views

urlpatterns = [
    path("", views.home, name="administrimi_home"),
]