"""Fail-closed browser operation boundary. No mutation or credential handling."""
from __future__ import annotations
from dataclasses import dataclass
from urllib.parse import urlparse


class ActionDenied(PermissionError):
    pass


@dataclass(frozen=True)
class BrowserPolicy:
    allowed_hosts: frozenset[str]
    permitted_actions: frozenset[str] = frozenset({"navigate", "read_text", "read_attribute", "screenshot"})

    def check(self, action: str, url: str) -> None:
        if action not in self.permitted_actions:
            raise ActionDenied("Action is outside the read-only policy")
        parsed = urlparse(url)
        if parsed.scheme != "https" or not parsed.hostname:
            raise ActionDenied("Only HTTPS navigation is permitted")
        if parsed.username or parsed.password or parsed.port not in (None, 443):
            raise ActionDenied("Credential-bearing or nonstandard URLs are prohibited")
        host = parsed.hostname.lower().rstrip(".")
        if host not in self.allowed_hosts:
            raise ActionDenied("Host is not in the explicit allowlist")


class ReadOnlyPage:
    """Playwright-compatible adapter; accepts an injected page for offline tests."""

    def __init__(self, page, policy: BrowserPolicy):
        self.page = page
        self.policy = policy

    def navigate(self, url: str):
        self.policy.check("navigate", url)
        return self.page.goto(url, wait_until="domcontentloaded")

    def read_text(self, selector: str) -> str:
        self.policy.check("read_text", self.page.url)
        if not selector or len(selector) > 512:
            raise ValueError("Selector must be nonempty and bounded")
        return self.page.locator(selector).inner_text()

    def read_attribute(self, selector: str, attribute: str):
        self.policy.check("read_attribute", self.page.url)
        if not selector or attribute not in {"href", "title", "aria-label", "data-testid"}:
            raise ActionDenied("Attribute is not permitted")
        return self.page.locator(selector).get_attribute(attribute)
