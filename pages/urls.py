from django.urls import path, include
from . import views

urlpatterns = [
    path("", views.home, name="home"),   # your existing front page line(s)

    path("", include("pages.login.urls")),
    path("administrimi/", include("pages.ui.administrimi.urls")),
    path("regjistrimi/", include("pages.ui.regjistrimi.urls")),
]