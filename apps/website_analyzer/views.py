from django.conf import settings
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404, redirect, render
from django.utils.translation import gettext as _
from django.views.decorators.http import require_POST, require_safe

from apps.projects.models import Project

from integrations.ai.registry import text_provider_is_configured

from .audit import build_audit
from .jobs import AnalysisAlreadyRunning, request_analysis
from .models import WebsiteAnalysis, WebsiteReport
from .report import ReportAlreadyRunning, can_write_report, default_language, request_report


# Headings of the written report follow the report's own language, so a
# Kiswahili report reads as one document when it is printed or shared.
REPORT_LABELS = {
    "en": {
        "summary": "Executive summary", "business": "The business, as the website presents it",
        "audience": "Audience:", "strengths": "Strengths", "problems": "Problems holding the website back",
        "impact": "Effect on the business:", "recommendations": "Recommendations",
        "benefit": "Expected benefit:", "opportunities": "Marketing opportunities",
        "unknowns": "What this analysis could not check", "evidence": "Evidence:",
        "high": "High", "medium": "Medium", "low": "Low",
        "now": "Do now", "soon": "Do soon", "later": "Later",
        "small": "small effort", "medium_effort": "medium effort", "large": "large effort",
    },
    "sw": {
        "summary": "Muhtasari", "business": "Biashara kama tovuti inavyoieleza",
        "audience": "Wateja walengwa:", "strengths": "Mambo mazuri", "problems": "Changamoto zinazoikwamisha tovuti",
        "impact": "Athari kwa biashara:", "recommendations": "Mapendekezo",
        "benefit": "Faida inayotarajiwa:", "opportunities": "Fursa za masoko",
        "unknowns": "Mambo ambayo uchambuzi huu haukuweza kupima", "evidence": "Ushahidi:",
        "high": "Kubwa", "medium": "Wastani", "low": "Ndogo",
        "now": "Fanya sasa", "soon": "Fanya hivi karibuni", "later": "Baadaye",
        "small": "kazi ndogo", "medium_effort": "kazi ya wastani", "large": "kazi kubwa",
    },
}


def _evidence_labels(audit):
    labels = {}
    for page in (audit or {}).get("pages", []):
        labels[page["ref"]] = {"ref": page["ref"], "label": page["title"] or page["url"],
                               "anchor": f"page-{page['ref']}"}
    for check in (audit or {}).get("checks", []):
        labels[check["ref"]] = {"ref": check["ref"], "label": check["title"],
                                "anchor": f"check-{check['ref']}"}
    return labels


def _with_evidence(data, audit):
    """Copy of the report data with each evidence reference turned into a
    label and an anchor on this page."""
    labels = _evidence_labels(audit)

    def expand(refs):
        return [labels[ref] for ref in refs or [] if ref in labels]

    data = dict(data or {})
    overview = dict(data.get("business_overview") or {})
    overview["evidence"] = expand(overview.get("evidence"))
    data["business_overview"] = overview
    for section in ("strengths", "problems", "recommendations", "opportunities"):
        data[section] = [dict(item, evidence=expand(item.get("evidence")))
                         for item in data.get(section) or []]
    data["summary_paragraphs"] = [p for p in (data.get("executive_summary") or "").split("\n\n") if p]
    return data


def _checks_by_category(audit):
    if not audit:
        return []
    return [
        dict(category, checks=[c for c in audit["checks"] if c["category"] == category["key"]])
        for category in audit["categories"]
        if any(c["category"] == category["key"] for c in audit["checks"])
    ]


@login_required
@require_POST
def start_analysis(request, project_pk):
    project = get_object_or_404(Project, pk=project_pk, owner=request.user)
    if not project.website_url:
        messages.error(request, _("Add a website address to this project before analyzing it."))
        return redirect(project)
    try:
        analysis = request_analysis(project)
    except AnalysisAlreadyRunning as exc:
        messages.info(request, _("An analysis of this website is already in progress."))
        return redirect(exc.analysis or project)
    messages.success(request, _("Website analysis started."))
    return redirect(analysis)


@login_required
@require_safe
def analysis_detail(request, project_pk, pk):
    analysis = get_object_or_404(
        WebsiteAnalysis.objects.select_related("project"),
        pk=pk,
        project_id=project_pk,
        project__owner=request.user,
    )
    pages = analysis.pages.all()
    report = WebsiteReport.objects.filter(analysis=analysis).first()
    finished = can_write_report(analysis)
    # A completed report shows the audit it was written from, so its evidence
    # references match; otherwise the audit is worked out from the pages.
    if report and report.audit:
        audit = report.audit
    else:
        audit = build_audit(analysis) if finished else None
    refs = {p["url"]: p["ref"] for p in (audit or {}).get("pages", [])}
    pages = list(pages)
    for page in pages:
        page.ref = refs.get(page.url, "") if page.status == "success" else ""
    return render(
        request,
        "website_analyzer/analysis_detail.html",
        {
            "analysis": analysis,
            "project": analysis.project,
            "pages": pages,
            "audit": audit,
            "audit_groups": _checks_by_category(audit),
            "report": report,
            "report_data": _with_evidence(report.data, audit) if report and report.data else None,
            "labels": REPORT_LABELS.get(report.language if report else "en", REPORT_LABELS["en"]),
            "can_write_report": finished,
            "ai_configured": text_provider_is_configured(),
            "ai_data_notice": settings.AI_TEXT_DATA_NOTICE,
            "report_languages": WebsiteReport.Language.choices,
            "suggested_language": report.language if report else default_language(analysis),
        },
    )


@login_required
@require_POST
def write_report(request, project_pk, pk):
    analysis = get_object_or_404(
        WebsiteAnalysis, pk=pk, project_id=project_pk, project__owner=request.user
    )
    if not text_provider_is_configured():
        messages.error(request, _("AI writing is not set up on this installation yet."))
        return redirect(analysis)
    if not can_write_report(analysis):
        messages.error(request, _("A report can only be written for a finished analysis."))
        return redirect(analysis)
    language = request.POST.get("language")
    if language not in WebsiteReport.Language.values:
        language = None
    try:
        request_report(analysis, language=language)
    except ReportAlreadyRunning:
        messages.info(request, _("The report is already being written."))
        return redirect(analysis)
    messages.success(request, _("Writing the full report. This page refreshes automatically."))
    return redirect(analysis.get_absolute_url() + "#report")
