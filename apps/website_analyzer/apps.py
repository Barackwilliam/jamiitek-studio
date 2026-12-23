from django.apps import AppConfig


class WebsiteAnalyzerConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "apps.website_analyzer"
    label = "website_analyzer"

    def ready(self):
        from apps.core.worker import JobHandler, register

        from .jobs import claim_next_analysis, fail_stale_analyses, run_analysis
        from .report import (
            claim_next_report,
            fail_stale_reports,
            queue_report_after_analysis,
            run_report,
        )
        from .signals import analysis_finished

        register(JobHandler(
            name="website analysis",
            claim=claim_next_analysis,
            run=run_analysis,
            fail_stale=fail_stale_analyses,
            describe=lambda analysis: f"{analysis.start_url} (#{analysis.pk})",
        ))
        register(JobHandler(
            name="website report",
            claim=claim_next_report,
            run=run_report,
            fail_stale=fail_stale_reports,
            describe=lambda report: f"report for analysis #{report.analysis_id}",
        ))
        analysis_finished.connect(
            queue_report_after_analysis, dispatch_uid="website_analyzer.queue_report"
        )
