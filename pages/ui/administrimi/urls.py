from django.urls import path
from . import views

urlpatterns = [
    path("", views.home, name="administrimi_home"),
    path("citizens/", views.citizens, name="administrimi_citizens"),
    path("citizens/<int:user_id>/", views.citizen_detail, name="administrimi_citizen_detail"),
    path("citizens/<int:user_id>/action/", views.citizen_action, name="administrimi_citizen_action"),
    path("help/", views.help_requests, name="administrimi_help"),
    path("help/<int:help_id>/status/", views.help_request_status, name="administrimi_help_status"),
    path("help/<int:help_id>/account/", views.help_account_action, name="administrimi_help_account"),
    path("census/", views.census_periods, name="administrimi_census"),
    path("census/change/", views.census_period_action, name="administrimi_census_action"),
    path("flag/", views.flag_account, name="administrimi_flag"),
    path("flagged/", views.flagged, name="administrimi_flagged"),
    path("flagged/<int:flag_id>/resolve/", views.flag_resolve, name="administrimi_flag_resolve"),
    path("staff/", views.staff, name="administrimi_staff"),
    path("staff/action/", views.staff_action, name="administrimi_staff_action"),
]