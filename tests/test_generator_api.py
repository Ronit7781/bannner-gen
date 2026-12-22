from fastapi.testclient import TestClient

from app.generator import generate
from app.intent import resolve
from app.llm import DemoClient
from app.main import app, client_dep
from app.schemas import GenerateRequest

REQ = GenerateRequest(kind="banner", width=300, height=100, images=1, description="Winter sale on all jackets")
BAD = '<div style="width:10px;height:10px">Hi</div>'
GOOD = (
    '<div style="width:300px;height:100px"><svg width="30" height="30" role="img" aria-label="art"></svg>'
    '<div>Winter sale</div><div>Jackets from today</div><a href="#">Shop now</a></div>'
)


class Scripted:
    mode = "demo"

    def __init__(self, replies):
        self.replies, self.calls = list(replies), []

    def complete(self, system, messages):
        self.calls.append(messages)
        return self.replies.pop(0) if len(self.replies) > 1 else self.replies[0]


def test_retries_with_errors_then_succeeds():
    client = Scripted([BAD, "```html\n" + GOOD + "\n```"])
    result = generate(REQ, client)
    assert result.valid and result.attempts == 2
    assert "failed these checks" in client.calls[1][-1]["content"]


def test_gives_up_after_three_attempts():
    result = generate(REQ, Scripted([BAD]))
    assert not result.valid and result.attempts == 3 and result.errors


def test_demo_client_passes_validation_for_both_kinds():
    assert generate(REQ, DemoClient()).valid
    for images in (0, 1, 2):
        for kind, w, h in (("banner", 728, 90), ("banner", 300, 250), ("banner", 160, 600), ("email", 600, 400)):
            r = resolve(GenerateRequest(kind=kind, width=w, height=h, images=images, description="Winter sale: 30% off all jackets"))
            out = generate(r, DemoClient())
            assert out.valid, (kind, w, h, images, out.errors)


def test_api_generate_and_bad_input():
    app.dependency_overrides[client_dep] = lambda: DemoClient()
    http = TestClient(app)
    ok = http.post("/api/generate", json={"kind": "banner", "width": 728, "height": 90, "description": "Big launch event this Friday"})
    assert ok.status_code == 200 and ok.json()["valid"] and ok.json()["mode"] == "demo"
    assert http.post("/api/generate", json={"description": "short"}).status_code == 422
    assert http.post("/api/generate", json={"width": 5000, "description": "A long enough description"}).status_code == 422
    app.dependency_overrides.clear()


def test_type_and_size_are_read_from_the_text():
    from app.intent import resolve

    banner = resolve(GenerateRequest(description="Leaderboard 970 x 250 for our summer sale"))
    assert (banner.kind, banner.width, banner.height, banner.images) == ("banner", 970, 250, 1)
    email = resolve(GenerateRequest(description="Welcome email for new members"))
    assert (email.kind, email.width, email.height, email.images) == ("email", 600, 400, 2)
    default = resolve(GenerateRequest(description="Sale banner for winter jackets"))
    assert (default.width, default.height) == (728, 90)
    explicit = resolve(GenerateRequest(description="Sale banner 300x250", width=320, height=100))
    assert (explicit.width, explicit.height) == (320, 100)


def test_api_works_with_only_a_description():
    app.dependency_overrides[client_dep] = lambda: DemoClient()
    data = TestClient(app).post("/api/generate", json={"description": "Banner 300x250 for our grand opening"}).json()
    app.dependency_overrides.clear()
    assert data["valid"] and (data["kind"], data["width"], data["height"]) == ("banner", 300, 250)


def test_broken_live_client_returns_json_error():
    from app.llm import BrokenClient

    app.dependency_overrides[client_dep] = lambda: BrokenClient(ValueError("bad key"))
    res = TestClient(app, raise_server_exceptions=False).post("/api/generate", json={"description": "Banner for our grand opening"})
    app.dependency_overrides.clear()
    assert res.status_code == 502 and "bad key" in res.json()["detail"]


PNG = "data:image/png;base64,iVBORw0KGgo="


def test_uploaded_images_are_inserted_after_generation():
    r = resolve(GenerateRequest(description="Grand opening: free coffee for guests", image_urls=[PNG, "https://x.com/b.jpg"]))
    assert r.images == 2
    out = generate(r, DemoClient())
    assert out.valid and PNG in out.html and "https://x.com/b.jpg" in out.html and "IMAGE_URL_" not in out.html


def test_the_model_never_sees_the_image_data():
    client = Scripted([GOOD.replace("<svg", '<img src="IMAGE_URL_1" alt="a"><svg')])
    r = resolve(GenerateRequest(kind="banner", width=300, height=100, description="Winter sale on all jackets", image_urls=[PNG]))
    out = generate(r, client)
    sent = " ".join(m["content"] for call in client.calls for m in call)
    assert out.valid and "base64" not in sent and PNG in out.html


def test_api_accepts_uploads_and_rejects_bad_links():
    app.dependency_overrides[client_dep] = lambda: DemoClient()
    http = TestClient(app)
    ok = http.post("/api/generate", json={"description": "Banner for our grand opening", "image_urls": [PNG]})
    bad = http.post("/api/generate", json={"description": "Banner for our grand opening", "image_urls": ["javascript:alert(1)"]})
    too_many = http.post("/api/generate", json={"description": "Banner for our grand opening", "image_urls": [PNG, PNG, PNG]})
    app.dependency_overrides.clear()
    assert ok.status_code == 200 and PNG in ok.json()["html"]
    assert bad.status_code == 422 and too_many.status_code == 422
