"""Works out the type and size from the user's own words, so one text box is enough."""
import re

from app.schemas import GenerateRequest

SIZE = re.compile(r"(\d{2,4})\s*(?:x|×|by)\s*(\d{2,4})", re.I)
EMAIL_WORDS = re.compile(r"\b(e-?mails?|emailers?|newsletters?|mailers?)\b", re.I)


def resolve(req: GenerateRequest) -> GenerateRequest:
    kind = req.kind or ("email" if EMAIL_WORDS.search(req.description) else "banner")
    width, height = req.width, req.height
    if width is None or height is None:
        found = SIZE.search(req.description)
        if found and 100 <= int(found[1]) <= 1200 and 50 <= int(found[2]) <= 1200:
            width, height = int(found[1]), int(found[2])
        else:
            width, height = (600, 400) if kind == "email" else (728, 90)
    images = req.images if req.images is not None else (2 if kind == "email" else 1)
    images = max(images, len(req.image_urls))
    return req.model_copy(update={"kind": kind, "width": width, "height": height, "images": images})
