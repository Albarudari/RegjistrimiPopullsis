from django.urls import path
from . import views

urlpatterns = [
    # Hap faqen kryesore te regjistrimit
    path("", views.home, name="regjistrimi_home"),
]