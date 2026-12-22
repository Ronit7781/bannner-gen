from app.validate import validate_banner, validate_email

GOOD = (
    '<div style="width:300px;height:100px"><svg width="40" height="40" role="img" aria-label="art"></svg>'
    '<div>Big sale</div><div>Everything half price</div><a href="#">Shop now</a></div>'
)
EMAIL = (
    '<table width="600" style="width:600px"><tr><td><img src="https://placehold.co/600x240" width="600" alt="Hero"></td></tr>'
    '<tr><td style="padding:8px">Welcome aboard</td></tr><tr><td>Here is everything you need to get started today</td></tr>'
    '<tr><td><a href="#" style="padding:8px">Get started</a></td></tr></table>'
)


def test_good_banner_passes():
    assert validate_banner(GOOD, 300, 100, images=1) == []


def test_wrong_size_fails():
    assert any("wide" in e for e in validate_banner(GOOD, 728, 100))


def test_script_and_events_fail():
    bad = GOOD.replace("<div", '<script>x()</script><div onclick="x()"')
    errors = validate_banner(bad, 300, 100)
    assert any("<script>" in e for e in errors) and any("event" in e for e in errors)


def test_unclosed_tag_fails():
    assert any("not closed" in e for e in validate_banner(GOOD.replace("</div>", ""), 300, 100))


def test_external_resource_fails():
    bad = GOOD.replace("Big", '<img src="https://x.com/a.png" alt="a"> Big')
    assert any("External" in e for e in validate_banner(bad, 300, 100))


def test_too_much_text_fails():
    bad = GOOD.replace("Everything half price", "word " * 70)
    assert any("too long" in e for e in validate_banner(bad, 300, 100))


def test_email_rules():
    assert validate_email(EMAIL, 600, images=1) == []
    assert any("table" in e for e in validate_email("<div style='x:y'>Hello there this is long enough</div>", 600))
    assert any("alt" in e for e in validate_email(EMAIL.replace("Welcome", '<img src="a.png"> Welcome'), 600, images=1))


def test_structure_rules():
    no_button = GOOD.replace('<a href="#">Shop now</a>', "<div>Shop now</div>")
    assert any("call-to-action" in e for e in validate_banner(no_button, 300, 100))
    assert any("2 image" in e for e in validate_banner(GOOD, 300, 100, images=2))
    assert any("image" in e for e in validate_email(EMAIL, 600, images=2))


def test_supplied_images_must_use_the_placeholders():
    token = GOOD.replace("<svg", '<img src="IMAGE_URL_1" alt="a"><svg')
    assert any("IMAGE_URL_1" in e for e in validate_banner(GOOD, 300, 100, sources=1))
    assert validate_banner(token, 300, 100, sources=1) == []


def test_other_outside_links_are_blocked():
    page = GOOD.replace("<svg", '<img src="https://mysite.com/a.png" alt="a"><svg')
    assert any("External" in e for e in validate_banner(page, 300, 100))
