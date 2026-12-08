from django.urls import path, include
from . import views
# faqja publike Help vjen prej administrimit
from pages.ui.administrimi import views as administrimi_views

urlpatterns = [
    path("", views.home, name="home"),

    path("", include("pages.login.urls")),
    # Help, s'ka nevoj me u logu
    path("help/", administrimi_views.help_page, name="help"),
    path("administrimi/", include("pages.ui.administrimi.urls")),
    path("regjistrimi/", include("pages.ui.regjistrimi.urls")),
]