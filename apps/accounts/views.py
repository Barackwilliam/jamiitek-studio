from datetime import timedelta

from django.contrib.auth import login
from django.contrib.auth import views as auth_views
from django.http import JsonResponse
from django.shortcuts import redirect, render
from django.utils.http import url_has_allowed_host_and_scheme
from django.utils.translation import gettext as _
from django.views.decorators.http import require_http_methods

from apps.core import ratelimit

from .forms import RateLimitedAuthenticationForm, SignupForm

SIGNUP_WINDOW = timedelta(hours=1)
SIGNUP_LIMIT_PER_IP = 10


def _safe_next(request):
    target = request.POST.get("next") or request.GET.get("next") or ""
    if target and url_has_allowed_host_and_scheme(
        target, allowed_hosts={request.get_host()}, require_https=request.is_secure()
    ):
        return target
    return ""


def _wants_json(request):
    """The studio's sign-up window (DEC-047) sends its forms in the background and wants a short JSON answer."""
    return request.headers.get("X-Studio-Modal") == "1"


def _form_errors(form, status=400):
    return JsonResponse({"ok": False, "errors": {name: [str(e) for e in errs] for name, errs in form.errors.items()}},
                        status=status)


def _claimed_scan_url(request):
    """Where to go after a free scan was moved into the new account."""
    claimed = getattr(request, "claimed_guest_scans", None)
    return claimed[-1].get_absolute_url() if claimed else ""


class LoginView(auth_views.LoginView):
    redirect_authenticated_user = True
    authentication_form = RateLimitedAuthenticationForm

    def get_success_url(self):
        # An explicit ?next= wins; otherwise show a free scan just moved here.
        if self.get_redirect_url():
            return self.get_redirect_url()
        return _claimed_scan_url(self.request) or super().get_success_url()

    def form_valid(self, form):
        response = super().form_valid(form)
        if _wants_json(self.request):
            return JsonResponse({"ok": True})
        return response

    def form_invalid(self, form):
        if _wants_json(self.request):
            return _form_errors(form)
        return super().form_invalid(form)


@require_http_methods(["GET", "POST"])
def signup(request):
    next_url = _safe_next(request)
    if request.user.is_authenticated:
        if _wants_json(request):
            return JsonResponse({"ok": True})
        return redirect(next_url or "core:home")
    form = SignupForm(request.POST or None)
    status = 200
    if request.method == "POST":
        ip = ratelimit.client_ip(request)
        if ratelimit.is_limited("signup-ip", ip, SIGNUP_LIMIT_PER_IP, SIGNUP_WINDOW):
            form.add_error(None, _("Too many sign-up attempts from your network. Please try again later."))
            status = 429
        else:
            ratelimit.record("signup-ip", ip)
            if form.is_valid():
                user = form.save()
                login(request, user)
                if _wants_json(request):
                    return JsonResponse({"ok": True})
                return redirect(next_url or _claimed_scan_url(request) or "core:home")
    if request.method == "POST" and _wants_json(request):
        return _form_errors(form, status if status != 200 else 400)
    return render(request, "accounts/signup.html", {"form": form, "next": next_url}, status=status)
