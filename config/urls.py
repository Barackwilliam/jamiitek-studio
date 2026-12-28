from django.contrib import admin
from django.urls import include, path

from apps.accounts import manage_sso
from apps.core.admin_api import admin_summary
from apps.creative_assets.pitch_api import pitch_poster

urlpatterns = [
    # /admin/login/ goes straight to the Manage sign-in form (?akiba=1 = local form).
    path("admin/login/", manage_sso.admin_login, name="admin-login-sso"),
    path("admin/", admin.site.urls),
    # Admin sign-in with the JamiiTek Manage account (apps/accounts/manage_sso.py).
    path("sso/manage/", manage_sso.start, name="manage-sso"),
    path("sso/manage/callback/", manage_sso.callback, name="manage-sso-callback"),
    # Read-only admin data for JamiiTek Manage (X-Admin-Key header).
    path("api/admin/summary/", admin_summary, name="admin-summary"),
    # Sample posters for LeadScout pitches (X-Pitch-Key header).
    path("api/pitch-poster/", pitch_poster, name="pitch-poster"),
    path("accounts/", include("apps.accounts.urls")),
    path("scan/", include("apps.website_analyzer.guest_urls")),
    path("projects/", include("apps.projects.urls")),
    path("projects/<int:project_pk>/analyses/", include("apps.website_analyzer.urls")),
    path("projects/<int:project_pk>/profile/", include("apps.business_profiles.urls")),
    path("projects/<int:project_pk>/content/", include("apps.marketing_content.urls")),
    path("projects/<int:project_pk>/media/", include("apps.creative_assets.urls")),
    path("projects/<int:project_pk>/videos/", include("apps.media_production.urls")),
    path("projects/<int:project_pk>/pack/", include("apps.content_packs.urls")),
    path("", include("apps.core.urls")),
]
