"""Deterministic checks for LLM-generated HTML. The model's output is treated as untrusted."""
import re
from html.parser import HTMLParser

VOID = {"area", "base", "br", "col", "embed", "hr", "img", "input", "link", "meta", "source", "track", "wbr"}
FORBIDDEN_TAGS = {"script", "iframe", "object", "embed", "form", "link", "meta"}
MAX_CHARS = 20_000


class _Scan(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.stack, self.errors, self.tags = [], [], set()
        self.text, self.events, self.external = [], [], []
        self.imgs_without_alt = 0
        self.imgs = self.svgs = 0
        self._skip = 0

    def handle_starttag(self, tag, attrs):
        self.tags.add(tag)
        data = dict(attrs)
        for name, value in attrs:
            if name.startswith("on"):
                self.events.append(name)
            if name in ("src", "href") and value and re.match(r"(?i)\s*(https?:)?//", value):
                self.external.append(value)
        if tag == "img":
            self.imgs += 1
            if not data.get("alt"):
                self.imgs_without_alt += 1
        if tag == "svg":
            self.svgs += 1
        if tag in ("style", "script"):
            self._skip += 1
        if tag not in VOID:
            self.stack.append(tag)

    def handle_startendtag(self, tag, attrs):
        self.handle_starttag(tag, attrs)
        if tag not in VOID:
            self.handle_endtag(tag)

    def handle_endtag(self, tag):
        if tag in VOID:
            return
        if tag in ("style", "script") and self._skip:
            self._skip -= 1
        if tag in self.stack:
            while self.stack[-1] != tag:
                self.errors.append(f"Tag <{self.stack.pop()}> is not closed")
            self.stack.pop()
        else:
            self.errors.append(f"Closing tag </{tag}> has no opening tag")

    def handle_data(self, data):
        if not self._skip and data.strip():
            self.text.append(data.strip())


def clean_html(raw: str) -> str:
    text = raw.strip()
    text = re.sub(r"^```[a-zA-Z]*\s*", "", text)
    text = re.sub(r"\s*```$", "", text)
    return text.strip()


def _scan(html: str) -> _Scan:
    s = _Scan()
    s.feed(html)
    s.close()
    for leftover in s.stack:
        s.errors.append(f"Tag <{leftover}> is not closed")
    return s


PLACEHOLDER = "https://placehold.co/"


def _common(html: str, s: _Scan) -> list[str]:
    errors = list(dict.fromkeys(s.errors))
    for tag in sorted(FORBIDDEN_TAGS & s.tags):
        errors.append(f"<{tag}> is not allowed")
    if s.events:
        errors.append("Inline event handlers (onclick and similar) are not allowed")
    blocked = [u for u in s.external if not u.startswith(PLACEHOLDER)]
    if blocked:
        errors.append("External resources are not allowed: " + ", ".join(blocked[:3]))
    if len(html) > MAX_CHARS:
        errors.append("HTML is too long")
    if s.imgs_without_alt:
        errors.append("Every <img> needs alt text")
    return errors


def _missing_sources(html: str, sources: int) -> list[str]:
    return [
        f"Use IMAGE_URL_{k} as the src of an <img> tag for the supplied image {k}"
        for k in range(1, sources + 1)
        if f"IMAGE_URL_{k}" not in html
    ]


def _has_cta(s: _Scan) -> bool:
    return "a" in s.tags or "button" in s.tags


def validate_banner(html: str, width: int, height: int, images: int = 1, sources: int = 0) -> list[str]:
    s = _scan(html)
    errors = _common(html, s) + _missing_sources(html, sources)
    if not re.search(rf"width\s*:\s*{width}px", html):
        errors.append(f"Banner must be exactly {width}px wide")
    if not re.search(rf"height\s*:\s*{height}px", html):
        errors.append(f"Banner must be exactly {height}px tall")
    if s.imgs + s.svgs < images:
        errors.append(f"Banner needs {images} image(s) (<img> or inline <svg>)")
    if not _has_cta(s):
        errors.append("Banner needs a call-to-action button (an <a> or <button>)")
    words = len(" ".join(s.text).split())
    if len(s.text) < 3:
        errors.append("Banner needs a heading, a subheading and a button label as separate text")
    if words > 60:
        errors.append(f"Banner text is too long ({words} words, max 60)")
    return errors


def validate_email(html: str, width: int, images: int = 2, sources: int = 0) -> list[str]:
    s = _scan(html)
    errors = _common(html, s) + _missing_sources(html, sources)
    if "table" not in s.tags:
        errors.append("Email must use a table-based layout")
    if "style=" not in html:
        errors.append("Email must use inline styles")
    if not re.search(rf"width\s*[:=]\s*[\"']?\s*{width}", html):
        errors.append(f"Email content must be {width}px wide")
    if s.imgs < images:
        errors.append(f"Email needs {images} image(s) written as <img> tags")
    if "a" not in s.tags:
        errors.append("Email needs a call-to-action button written as an <a> tag")
    if len(s.text) < 3 or len(" ".join(s.text).split()) < 8:
        errors.append("Email needs a heading, a subheading, short body text and a button label")
    return errors


def validate(kind: str, html: str, req) -> list[str]:
    sources = len(req.image_urls)
    if kind == "banner":
        return validate_banner(html, req.width, req.height, req.images, sources)
    return validate_email(html, req.width, req.images, sources)
