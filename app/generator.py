from dataclasses import dataclass

from app.llm import LLMClient
from app.prompts import fix_prompt, system_prompt, user_prompt
from app.schemas import GenerateRequest
from app.validate import clean_html, validate

MAX_ATTEMPTS = 3


def insert_images(html: str, sources: list[str]) -> str:
    """The model only ever sees IMAGE_URL_n. The real links or uploaded images go in afterwards."""
    for i, source in enumerate(sources, start=1):
        html = html.replace(f"IMAGE_URL_{i}", source)
    return html


@dataclass
class Result:
    html: str
    valid: bool
    attempts: int
    errors: list[str]


def generate(req: GenerateRequest, client: LLMClient, max_attempts: int = MAX_ATTEMPTS) -> Result:
    """Ask the model, check the output with code, and retry with the exact errors if it fails."""
    messages = [{"role": "user", "content": user_prompt(req)}]
    html, errors = "", []
    for attempt in range(1, max_attempts + 1):
        raw = client.complete(system_prompt(req), messages)
        html = clean_html(raw)
        errors = validate(req.kind, html, req)
        if not errors:
            return Result(insert_images(html, req.image_urls), True, attempt, [])
        messages += [{"role": "assistant", "content": raw}, {"role": "user", "content": fix_prompt(errors)}]
    return Result(insert_images(html, req.image_urls), False, max_attempts, errors)
