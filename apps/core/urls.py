from django.urls import path

from apps.creative_assets import dashboard, guest

from . import views

app_name = "core"

urlpatterns = [
    path("", views.home, name="home"),
    path("health/", views.health, name="health"),
    path("studio/new/", dashboard.dashboard_start, name="studio_start"),
    path("studio/try/", guest.try_studio, name="studio_try"),
    path("studio/try/templates/", guest.choose, name="studio_try_choose"),
    path("studio/claim/", guest.claim, name="studio_claim"),
    path("studio/saved/delete-all/", dashboard.delete_saved_online, name="studio_delete_saved"),
]
