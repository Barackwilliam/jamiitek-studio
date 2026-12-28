from django.urls import path, re_path

from . import design_views, views

app_name = "creative_assets"

urlpatterns = [
    path("", views.library, name="library"),
    path("upload/", views.upload, name="upload"),
    path("import/", views.import_from_website, name="import"),
    re_path(r"^images/(?P<pk>\d+)/(?P<variant>full|thumb)/$", views.asset_file, name="asset_file"),
    path("images/<int:pk>/delete/", views.asset_delete, name="asset_delete"),
    path("posters/new/", views.poster_create, name="poster_create"),
    path("posters/<int:pk>/", views.poster_detail, name="poster"),
    path("posters/<int:pk>/file/", views.poster_file, name="poster_file"),
    path("posters/<int:pk>/delete/", views.poster_delete, name="poster_delete"),
    path("create/", design_views.design_choose, name="create"),
    path("design/photos/", design_views.design_photos, name="design_photos"),
    path("design/new/", design_views.design_new, name="design_new"),
    path("design/<int:pk>/", design_views.design_edit, name="design_edit"),
    path("design/save/", design_views.design_save, name="design_save"),
    path("design/upload/", design_views.design_upload, name="design_upload"),
]
