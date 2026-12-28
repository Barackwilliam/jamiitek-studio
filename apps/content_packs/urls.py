from django.urls import path

from . import views

app_name = "content_packs"

urlpatterns = [
    path("start/", views.start, name="start"),
    path("<int:pk>/", views.detail, name="detail"),
    path("<int:pk>/download/", views.download, name="download"),
]
