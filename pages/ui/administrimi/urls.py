from django.urls import path
from . import views

urlpatterns = [
    # Hap faqen kryesore te administrimit
    path("", views.home, name="administrimi_home"),
]