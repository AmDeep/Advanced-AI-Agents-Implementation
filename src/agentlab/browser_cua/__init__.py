"""Playwright-backed local browser computer-use reference application."""
from .agent import BrowserTaskAgent
from .application import BrowserCUAApplication
from .models import BrowserAction, BrowserObservation, BrowserTask
from .policy import BrowserActionPolicy, BrowserPolicyError
from .privacy import BrowserTextRedactor
from .session import BrowserActionError, BrowserRuntimeUnavailable, PlaywrightBrowserSession

__all__ = [
    "BrowserAction", "BrowserActionError", "BrowserActionPolicy", "BrowserCUAApplication",
    "BrowserObservation", "BrowserPolicyError", "BrowserRuntimeUnavailable", "BrowserTask",
    "BrowserTaskAgent", "BrowserTextRedactor", "PlaywrightBrowserSession",
]
