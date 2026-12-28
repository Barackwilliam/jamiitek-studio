from django.apps import AppConfig


class ContentPacksConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "apps.content_packs"
    label = "content_packs"

    def ready(self):
        from apps.core.worker import JobHandler, register

        from .pipeline import claim_next_pack, fail_stale_packs, run_pack_step

        register(JobHandler(
            name="Content pack",
            claim=claim_next_pack,
            run=run_pack_step,
            fail_stale=fail_stale_packs,
            describe=lambda pack: f"pack #{pack.pk} ({pack.stage}) for project #{pack.project_id}",
        ))
