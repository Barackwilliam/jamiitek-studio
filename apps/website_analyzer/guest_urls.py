from django.urls import path

from . import guest_views

app_name = "scan"

urlpatterns = [
    path("", guest_views.scan_start, name="start"),
    path("<int:pk>/", guest_views.scan_detail, name="detail"),
]
