"""Ephemeral Playwright browser session with network-deny defaults."""
from __future__ import annotations

from contextlib import AbstractContextManager
import hashlib
import os
from pathlib import Path
import shutil
from typing import Any

from .models import BrowserAction, BrowserObservation
from .policy import BrowserActionPolicy
from .privacy import BrowserTextRedactor


class BrowserRuntimeUnavailable(RuntimeError):
    pass


class BrowserActionError(RuntimeError):
    pass


class PlaywrightBrowserSession(AbstractContextManager):
    """A fresh context per task; all network requests are denied by default."""

    def __init__(self, policy: BrowserActionPolicy | None = None, *, executable_path: str | None = None,
                 headless: bool = True, action_timeout_ms: int = 4_000) -> None:
        self.policy = policy or BrowserActionPolicy()
        self.executable_path = executable_path or os.environ.get("AGENTLAB_CHROMIUM_EXECUTABLE") or shutil.which("chromium") or shutil.which("google-chrome")
        self.headless = headless
        self.action_timeout_ms = action_timeout_ms
        self._playwright = None
        self._browser = None
        self._context = None
        self._page = None
        self._observation_sequence = 0
        self.network_denials: list[dict[str, str]] = []
        self.redactor = BrowserTextRedactor()

    def __enter__(self) -> "PlaywrightBrowserSession":
        try:
            from playwright.sync_api import sync_playwright
        except ImportError as exc:  # pragma: no cover - optional dependency boundary
            raise BrowserRuntimeUnavailable("install the browser extra: pip install -e '.[cua]'") from exc
        try:
            self._playwright = sync_playwright().start()
            launch_kwargs: dict[str, Any] = {"headless": self.headless}
            if self.executable_path:
                launch_kwargs["executable_path"] = self.executable_path
            self._browser = self._playwright.chromium.launch(**launch_kwargs)
            self._context = self._browser.new_context(
                accept_downloads=False,
                service_workers="block",
                ignore_https_errors=False,
            )
            if self.policy.block_all_network_requests:
                self._context.route("**/*", self._deny_request)
            self._page = self._context.new_page()
            self._page.set_default_timeout(self.action_timeout_ms)
            return self
        except Exception as exc:
            self.close()
            raise BrowserRuntimeUnavailable(f"cannot start isolated Chromium context: {type(exc).__name__}: {exc}") from exc

    def __exit__(self, exc_type, exc, tb) -> None:
        self.close()
        return None

    def close(self) -> None:
        for resource in (self._context, self._browser):
            try:
                if resource is not None:
                    resource.close()
            except Exception:
                pass
        try:
            if self._playwright is not None:
                self._playwright.stop()
        except Exception:
            pass
        self._context = self._browser = self._playwright = self._page = None

    def _deny_request(self, route) -> None:
        self.network_denials.append({"url": route.request.url[:500], "reason": "network-disabled-by-policy"})
        route.abort("blockedbyclient")

    @property
    def page(self):
        if self._page is None:
            raise BrowserRuntimeUnavailable("browser session is not active")
        return self._page

    def open_html(self, path: str | Path) -> BrowserObservation:
        source = Path(path).resolve()
        if not source.is_file() or source.suffix.lower() not in {".html", ".htm"}:
            raise ValueError("browser fixture must be an existing HTML file")
        html = source.read_text(encoding="utf-8")
        if len(html.encode("utf-8")) > 250_000:
            raise ValueError("HTML fixture exceeds 250 KB")
        self.page.set_content(html, wait_until="domcontentloaded", timeout=self.action_timeout_ms)
        return self.observe()

    def observe(self) -> BrowserObservation:
        page = self.page
        try:
            title = page.title()
            text = page.locator("body").inner_text(timeout=self.action_timeout_ms)
            elements = page.locator("button,a,input,textarea,select,[role='button']").evaluate_all(
                "nodes => nodes.map(node => ({tag: node.tagName.toLowerCase(), "
                "role: node.getAttribute('role') || '', "
                "name: (node.getAttribute('aria-label') || node.innerText || node.getAttribute('placeholder') || '').trim().slice(0,120), "
                "type: node.getAttribute('type') || ''}))"
            )
        except Exception as exc:
            raise BrowserActionError(f"cannot observe browser page: {type(exc).__name__}: {exc}") from exc
        title, title_redactions = self.redactor.redact(title)
        bounded_text = text[:self.policy.max_visible_text_chars]
        bounded_text, text_redactions = self.redactor.redact(bounded_text)
        elements = elements[:self.policy.max_dom_nodes_reported]
        safe_elements = []
        element_redactions = 0
        for element in elements:
            safe_name, count = self.redactor.redact(str(element.get("name", "")))
            element_redactions += count
            safe_elements.append({**element, "name": safe_name})
        self._observation_sequence += 1
        digest = hashlib.sha256((title + "\0" + bounded_text + "\0" + repr(safe_elements)).encode("utf-8")).hexdigest()
        return BrowserObservation(self._observation_sequence, page.url, title, bounded_text,
                                  tuple(safe_elements), digest, title_redactions + text_redactions + element_redactions)

    def execute(self, action: BrowserAction, *, used_actions: int) -> dict[str, Any]:
        self.policy.validate(action, used_actions=used_actions)
        locator = self.page.get_by_role(action.role, name=action.accessible_name, exact=True)
        count = locator.count()
        if self.policy.unique_locator_required and count != 1:
            raise BrowserActionError(f"semantic locator must resolve exactly once; found {count}")
        if count < 1 or not locator.first.is_visible():
            raise BrowserActionError("semantic locator is missing or not visible")
        try:
            if action.action_type == "click":
                locator.first.click(timeout=self.action_timeout_ms)
            elif action.action_type == "fill":
                locator.first.fill(action.value or "", timeout=self.action_timeout_ms)
            elif action.action_type == "press":
                locator.first.press(action.value or "", timeout=self.action_timeout_ms)
        except Exception as exc:
            raise BrowserActionError(f"browser action failed: {type(exc).__name__}: {exc}") from exc
        return {"action_id": action.action_id, "status": "executed", "locator_count": count,
                "action_type": action.action_type, "role": action.role,
                "accessible_name": action.accessible_name}

    def screenshot(self, path: str | Path) -> None:
        destination = Path(path)
        destination.parent.mkdir(parents=True, exist_ok=True)
        self.page.screenshot(path=str(destination), full_page=True, animations="disabled")

    def storage_state(self) -> dict[str, Any]:
        """Return non-secret storage metadata only; never export cookie values."""
        if self._context is None:
            return {"cookies": 0, "origins": 0}
        state = self._context.storage_state()
        return {"cookies": len(state.get("cookies", [])), "origins": len(state.get("origins", []))}
