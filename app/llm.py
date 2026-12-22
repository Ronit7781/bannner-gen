import html
import os
import re
from typing import Protocol

from app.templates import banner_html, derive_copy, email_html


class LLMClient(Protocol):
    mode: str

    def complete(self, system: str, messages: list[dict]) -> str: ...


class AnthropicClient:
    """Live mode. Needs ANTHROPIC_API_KEY. Set ANTHROPIC_MODEL to change the model."""

    mode = "live"

    def __init__(self):
        import anthropic

        self.client = anthropic.Anthropic()
        self.model = os.getenv("ANTHROPIC_MODEL", "claude-sonnet-5-5")

    def complete(self, system: str, messages: list[dict]) -> str:
        reply = self.client.messages.create(
            model=self.model, max_tokens=2000, system=system, messages=messages
        )
        return "".join(block.text for block in reply.content if block.type == "text")


class DemoClient:
    """Runs without an API key so the app and tests work offline. It uses fixed layouts."""

    mode = "demo"

    def complete(self, system: str, messages: list[dict]) -> str:
        prompt = messages[0]["content"]
        field = lambda name: re.search(rf"^{name}: (.*)$", prompt, re.M).group(1).strip()
        kind, (width, height) = field("Type"), (int(n) for n in field("Size").split("x"))
        images = int(field("Images"))
        urls = [u.strip() for u in field("Image placeholders").split(",") if u.strip().startswith("IMAGE_URL_")]
        head, sub = derive_copy(field("Description"), field("Headline"), field("Subheading"))
        color, cta = field("Brand color"), html.escape(field("Button text"))
        if kind == "banner":
            return banner_html(width, height, color, head, sub, cta, images, urls)
        custom = field("Headline") != "(write one)" or field("Subheading") != "(write one)"
        body = field("Description") if custom else "Tap the button below to get started."
        return email_html(width, color, head, sub, cta, images, urls, body)


class BrokenClient:
    """Returned when the live client cannot start, so the API answers with a clear JSON error."""

    mode = "live"

    def __init__(self, error: Exception):
        self.error = f"{type(error).__name__}: {error}"[:300]

    def complete(self, system: str, messages: list[dict]) -> str:
        raise RuntimeError(f"Could not start the Claude client ({self.error})")


def get_client() -> LLMClient:
    if not os.getenv("ANTHROPIC_API_KEY"):
        return DemoClient()
    try:
        return AnthropicClient()
    except Exception as error:
        return BrokenClient(error)
