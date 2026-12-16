"""Premium UI layer: local background cache, Bootstrap Icons and CSS ordering."""
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CSS_DIR = ROOT / "static" / "css"
BACKGROUNDS = ROOT / "static" / "images" / "backgrounds"
TEMPLATES = ROOT / "templates"

REMOTE_URL = re.compile(r"url\(\s*['\"]?(?:https?:)?//", re.I)
CSS_IMAGE = re.compile(r"url\(\"(\.\./images/backgrounds/[^\"]+)\"\)")
ICON_CALL = re.compile(r"icon\(\s*'([a-z0-9-]+)'")


def test_stylesheets_never_hotlink_background_images():
    for path in sorted(CSS_DIR.glob("*.css")):
        assert not REMOTE_URL.search(path.read_text(encoding="utf-8")), path.name


def test_css_background_references_are_cached_files():
    referenced = set()
    for path in sorted(CSS_DIR.glob("*.css")):
        referenced.update(CSS_IMAGE.findall(path.read_text(encoding="utf-8")))
    assert referenced
    for relative in referenced:
        assert (CSS_DIR / relative).is_file(), relative


def test_background_sources_are_recorded():
    sources = (BACKGROUNDS / "SOURCES.md").read_text(encoding="utf-8")
    for name in ("welcome", "home", "troubleshooting", "account", "dashboard", "learning", "admin"):
        image = BACKGROUNDS / f"{name}.webp"
        assert image.is_file() and image.stat().st_size > 10_000
        assert f"`{name}.webp`" in sources
    assert "https://www.pexels.com/license/" in sources


def test_premium_layer_loads_after_the_visual_layer():
    base = (TEMPLATES / "base.html").read_text(encoding="utf-8")
    assert "css/premium.css" in base
    assert base.index("css/visuals.css") < base.index("css/premium.css")


def test_studio_layer_loads_last_and_uses_only_local_styling():
    base = (TEMPLATES / "base.html").read_text(encoding="utf-8")
    assert "css/studio.css" in base
    assert base.index("css/premium.css") < base.index("css/studio.css")
    studio = (CSS_DIR / "studio.css").read_text(encoding="utf-8")
    assert "url(" not in studio
    assert ".studio-deck" in studio and ".studio-chat" in studio
    assert "studio-2" in base  # cache-bust the new look for returning browsers
    # The reply composer must never be hidden because the AI key is missing.
    assert "chat-reply-form.is-ai-off { display: none" not in studio
    assert ".model-quickpick" in studio


def test_global_typography_uses_inter_and_a_unified_scale():
    base = (TEMPLATES / "base.html").read_text(encoding="utf-8")
    typography = (CSS_DIR / "typography.css").read_text(encoding="utf-8")
    style = (CSS_DIR / "style.css").read_text(encoding="utf-8")

    assert "family=Inter" in base
    assert "css/typography.css" in base
    assert "--font-sans: \"Inter\"" in typography
    assert "--type-page-title:" in typography
    assert "--type-section-heading:" in typography
    assert "--type-card-title:" in typography
    assert "--type-body:" in typography
    assert "--type-button:" in typography
    assert "--type-caption:" in typography
    assert "--heading: \"Inter\"" in style
    assert "--body: \"Inter\"" in style
    assert "Bricolage Grotesque" not in base
    assert "Public Sans" not in base


def test_templates_use_inline_bootstrap_icons_with_no_font_or_cdn():
    icons = (TEMPLATES / "_icons.html").read_text(encoding="utf-8")
    base = (TEMPLATES / "base.html").read_text(encoding="utf-8")
    assert "Bootstrap Icons" in icons
    assert "bootstrap-icons.min.css" not in base
    assert 'viewBox="0 0 16 16"' in icons

    defined = set(re.findall(r"'([a-z0-9-]+)':\s*'", icons))
    used = set()
    for path in TEMPLATES.rglob("*.html"):
        used.update(ICON_CALL.findall(path.read_text(encoding="utf-8")))
    assert used <= defined, sorted(used - defined)
