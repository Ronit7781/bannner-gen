from app.schemas import GenerateRequest

SYSTEM_BANNER = """You are a front-end developer who writes production-ready HTML and CSS banners.
Structure (required): image(s), a main heading, a subheading below it, then a call-to-action button written as an <a> tag.
In a very wide, short banner place the images on the left, the heading and subheading in the middle and the button on the right. Otherwise stack them top to bottom and center them.
Rules:
- Output only one HTML snippet with inline CSS. No explanations, no markdown.
- The outer banner element must be exactly the requested width and height in px.
- Use exactly the requested number of images. For each listed image placeholder (IMAGE_URL_1, IMAGE_URL_2), write that exact word as the src of an <img> tag with alt text; it is replaced later. For any other image, draw a simple inline <svg> graphic in the brand colors. Never invent other image links.
- Use only HTML and CSS: no JavaScript. Use web-safe fonts with fallbacks.
- Choose a text color with good contrast against the brand color. Keep all text inside the banner and the whole text under 40 words.
- Close every tag."""

SYSTEM_EMAIL = """You are a developer who writes HTML emails that work in Gmail and Outlook.
Structure (required), top to bottom: the requested number of images (side by side when two), a main heading, a subheading below it, one or two short sentences, then one call-to-action button written as a styled <a> tag.
Rules:
- Output only the HTML. No explanations, no markdown.
- Use a table-based layout with inline styles. No JavaScript, no <style> blocks, no external stylesheets.
- Content width must be exactly the requested width in px, centered.
- For each listed image placeholder (IMAGE_URL_1, IMAGE_URL_2), write that exact word as the src of an <img> tag with alt text; it is replaced later. For any other image use <img src="https://placehold.co/WIDTHxHEIGHT"> sized to fit, with alt text. Never invent other image links.
- Close every tag."""


def placeholders(req: GenerateRequest) -> list[str]:
    return [f"IMAGE_URL_{i + 1}" for i in range(len(req.image_urls))]


def system_prompt(req: GenerateRequest) -> str:
    return SYSTEM_BANNER if req.kind == "banner" else SYSTEM_EMAIL


def user_prompt(req: GenerateRequest) -> str:
    return (
        f"Type: {req.kind}\n"
        f"Size: {req.width}x{req.height}\n"
        f"Brand color: {req.brand_color}\n"
        f"Button text: {req.button_text}\n"
        f"Headline: {req.headline or '(write one)'}\n"
        f"Subheading: {req.subheadline or '(write one)'}\n"
        f"Images: {req.images}\n"
        f"Image placeholders: {', '.join(placeholders(req)) or 'none'}\n"
        f"Description: {req.description}\n"
        "Create it now."
    )


def fix_prompt(errors: list[str]) -> str:
    listed = "\n".join(f"- {e}" for e in errors)
    return (
        "Your HTML failed these checks:\n"
        f"{listed}\n"
        "Fix only these problems, keep everything else, and return the full corrected HTML only."
    )
