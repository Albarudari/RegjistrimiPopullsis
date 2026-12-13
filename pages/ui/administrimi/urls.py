from django.urls import path
from . import views

urlpatterns = [
    path("", views.home, name="administrimi_home"),
    path("citizens/", views.citizens, name="administrimi_citizens"),
    path("citizens/<int:user_id>/", views.citizen_detail, name="administrimi_citizen_detail"),
    path("help/", views.help_requests, name="administrimi_help"),
    path("help/<int:help_id>/status/", views.help_request_status, name="administrimi_help_status"),
    path("census/", views.census_periods, name="administrimi_census"),
    path("census/change/", views.census_period_action, name="administrimi_census_action"),
]
