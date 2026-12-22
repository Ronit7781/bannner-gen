import re
from typing import Literal, Optional

from pydantic import BaseModel, Field, field_validator

URL = re.compile(r"^https?://[^\s\"'<>]{1,500}$")
UPLOAD = re.compile(r"^data:image/(png|jpeg|webp|gif);base64,[A-Za-z0-9+/=]+$")
MAX_UPLOAD_CHARS = 2_000_000


class GenerateRequest(BaseModel):
    """Only `description` is required. Type, size and image count are worked out when left out."""

    description: str = Field(min_length=10, max_length=500)
    kind: Optional[Literal["banner", "email"]] = None
    width: Optional[int] = Field(default=None, ge=100, le=1200)
    height: Optional[int] = Field(default=None, ge=50, le=1200)
    brand_color: str = Field(default="#0B7A75", pattern=r"^#[0-9a-fA-F]{6}$")
    button_text: str = Field(default="Learn more", min_length=1, max_length=24)
    headline: Optional[str] = Field(default=None, max_length=80)
    subheadline: Optional[str] = Field(default=None, max_length=160)
    images: Optional[int] = Field(default=None, ge=0, le=2)
    image_urls: list[str] = Field(default_factory=list, max_length=2)

    @field_validator("image_urls")
    @classmethod
    def urls_must_be_http(cls, urls):
        for url in urls:
            if url.startswith("data:"):
                if len(url) > MAX_UPLOAD_CHARS or not UPLOAD.match(url):
                    raise ValueError("Uploaded images must be PNG, JPEG, WebP or GIF and under about 1.4 MB")
            elif not URL.match(url):
                raise ValueError("Image links must start with http:// or https://")
        return urls


class GenerateResponse(BaseModel):
    html: str
    valid: bool
    attempts: int
    errors: list[str]
    mode: Literal["demo", "live"]
    kind: Literal["banner", "email"]
    width: int
    height: int
