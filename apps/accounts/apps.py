from django.apps import AppConfig


class AccountsConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "apps.accounts"
    label = "accounts"

    def ready(self):
        from django.contrib.auth.signals import user_logged_in

        from .signals import claim_guest_scans_on_login

        user_logged_in.connect(claim_guest_scans_on_login, dispatch_uid="accounts.claim_guest_scans")
