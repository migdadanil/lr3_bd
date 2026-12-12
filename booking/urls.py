from django.urls import path
from . import views
from .api import reservation_api

urlpatterns = [
    path("", views.home, name="home"),
    path("schedule/", views.schedule, name="schedule"),
    path("equipment/", views.equipment_list, name="equipment_list"),
    path("reservations/", views.reservation_list, name="reservation_list"),
    path("history/", views.reservation_history, name="reservation_history"),
    path("reservations/new/", views.reservation_create, name="reservation_create"),
    path("reservations/<int:pk>/", views.reservation_detail, name="reservation_detail"),
    path("reservations/<int:pk>/edit/", views.reservation_edit, name="reservation_edit"),
    path("reservations/<int:pk>/cancel/", views.reservation_cancel, name="reservation_cancel"),
    path("reservations/<int:pk>/delete/", views.reservation_delete, name="reservation_delete"),
    path("profiles/<int:pk>/", views.public_profile, name="public_profile"),
    path("profile/settings/", views.profile_settings, name="profile_settings"),
    path("api/reservations/", reservation_api, name="reservation_api"),
]
