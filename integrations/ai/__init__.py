"""Text generation providers.

Application code depends only on `TextGenerationProvider` and the errors
below; which provider is used is configuration (DEC-011, DEC-021).
"""

from dataclasses import dataclass, field


class ProviderError(Exception):
    """Base error. `message` is safe to show users; details stay in the logs."""

    code = "provider_error"
    message = "The AI service could not complete the request. Please try again later."

    def __init__(self, detail=""):
        super().__init__(detail or self.message)
        self.detail = detail


class ProviderNotConfigured(ProviderError):
    code = "not_configured"
    message = "AI text generation is not set up on this installation yet."


class ProviderAuthError(ProviderError):
    code = "auth_error"
    message = "The AI service rejected our access key. The administrator needs to check the configuration."


class ProviderRateLimited(ProviderError):
    code = "rate_limited"
    message = ("The free AI quota has been reached for now. Your work is saved; "
               "please try again later.")

    def __init__(self, detail="", retry_after=None):
        super().__init__(detail)
        # Seconds the provider asked us to wait, when it said so.
        self.retry_after = retry_after


class ProviderRequestTooLarge(ProviderError):
    code = "too_large"
    message = ("The request is larger than the AI service allows on its current plan. "
               "Try again later, or choose a model with higher limits.")


class ProviderUnavailable(ProviderError):
    code = "unavailable"
    message = "The AI service is not responding right now. Your work is saved; please try again later."


class ProviderBadResponse(ProviderError):
    code = "bad_response"
    message = "The AI service returned an answer we could not use. Please try again."


@dataclass(frozen=True)
class TextGenerationRequest:
    system_prompt: str
    user_prompt: str
    temperature: float = 0.7
    max_output_tokens: int = 2048
    json_output: bool = True
    # "low", "medium" or "high" for reasoning models; empty sends nothing.
    reasoning_effort: str = ""


@dataclass(frozen=True)
class TextGenerationResult:
    text: str
    provider: str
    model: str
    usage: dict = field(default_factory=dict)


class TextGenerationProvider:
    name = ""
    model = ""

    def generate(self, request):
        """Return a TextGenerationResult or raise a ProviderError."""
        raise NotImplementedError
