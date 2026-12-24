import logging

from django.contrib import messages
from django.utils.translation import ngettext

logger = logging.getLogger(__name__)


def claim_guest_scans_on_login(sender, request, user, **kwargs):
    """After sign-up or log-in, move this browser's free scans to the account."""
    if request is None:
        return
    from apps.website_analyzer.guest import claim_guest_scans, read_token

    try:
        claimed = claim_guest_scans(user, read_token(request))
    except Exception:
        # Logging in must never fail because of a free scan.
        logger.exception("Could not move guest scans to user %s", user.pk)
        return
    request.claimed_guest_scans = claimed
    if claimed:
        messages.success(request, ngettext(
            "Your free scan is now in your account, and the full analysis has started.",
            "Your %(count)d free scans are now in your account, and full analyses have started.",
            len(claimed),
        ) % {"count": len(claimed)})
