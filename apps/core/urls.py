from django.urls import path

from apps.creative_assets import dashboard

from . import views

app_name = "core"

urlpatterns = [
    path("", views.home, name="home"),
    path("health/", views.health, name="health"),
    path("studio/new/", dashboard.dashboard_start, name="studio_start"),
]
