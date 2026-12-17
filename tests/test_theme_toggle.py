"""Regression tests for the shared top header and theme toggle."""
import json
import re
from pathlib import Path

from extensions import db
from models import Device, TroubleshootingSession, User
from services import decision_tree_service as tree

ROOT = Path(__file__).resolve().parent.parent
TEMPLATES = ROOT / "templates"
FRONTEND = ROOT / "frontend"
CSS = ROOT / "static" / "css"
STATIC = ROOT / "static"


def _read(path):
    return Path(path).read_text(encoding="utf-8")


def _shell_props(html):
    match = re.search(
        r'<script id="app-shell-props" type="application/json">(.*?)</script>',
        html,
        re.S,
    )
    assert match, "page must expose the shared React shell props"
    return json.loads(match.group(1))


def _walk_to_end(client):
    for _ in range(40):
        with client.session_transaction() as browser_session:
            node = tree.TREE[browser_session["ts"]["node"]]
        if node["type"] not in ("question", "step"):
            return node
        choice = "0" if node["type"] == "question" else "fixed"
        client.post("/troubleshoot/answer", data={"choice": choice})
    raise AssertionError("the interview never ended")


# ---------- one shared header, one toggle ----------

def test_shared_header_keeps_theme_toggle_and_sidebar_keeps_the_account_profile():
    source = _read(FRONTEND / "main.jsx")
    assert source.count("<ThemeToggle") == 1
    assert 'if (!props.authenticated) return null;' in source
    assert '<header className="app-header"' in source
    assert "app-header-left" in source and "app-header-brand" in source
    assert "app-menu-button" in source
    assert "app-header-actions" in source
    header = source.split('<header className="app-header"', 1)[1].split("</header>", 1)[0]
    assert "<ThemeToggle />" in header
    assert "app-account-profile" not in header
    sidebar = source.split('<aside id="primary-navigation"', 1)[1].split("</aside>", 1)[0]
    account_footer = sidebar.split('className="app-account app-sidebar-account"', 1)[1]
    assert account_footer.index("app-account-profile") < account_footer.index("app-logout")
    assert "chat-welcome-theme" not in source
    assert "app-mobilebar" not in source
    assert "app-mobile-user" not in source


def test_old_page_card_theme_buttons_are_removed_but_start_over_remains():
    for path in TEMPLATES.rglob("*.html"):
        if path.name == "_theme_toggle.html":
            continue
        source = _read(path)
        assert "data-theme-toggle" not in source, path.name
        assert "theme_toggle(" not in source, path.name
        assert "_theme_toggle.html" not in source, path.name

    interview = _read(TEMPLATES / "troubleshoot" / "interview.html")
    assert interview.count("restart_btn(tr('Start over')") == 2
    assert "chat-head-theme" not in interview

    settings = _read(TEMPLATES / "auth" / "settings.html")
    assert "Dark mode" in settings and "Light mode" in settings
    assert "top header" in settings and "next to your profile" in settings


def test_react_toggle_has_correct_labels_icons_and_accessibility():
    source = _read(FRONTEND / "main.jsx")
    toggle = source.split("function ThemeToggle", 1)[1].split("\n}\n", 1)[0]
    assert 'const label = dark ? "Light mode" : "Dark mode";' in toggle
    assert 'const shortLabel = dark ? "Light" : "Dark";' in toggle
    assert "aria-label={label}" in toggle
    assert "aria-pressed={dark}" in toggle
    assert 'title={dark ? "Switch to light mode" : "Switch to dark mode"}' in toggle
    assert "bi-moon-stars theme-toggle-icon theme-toggle-moon" in toggle
    assert "bi-sun theme-toggle-icon theme-toggle-sun" in toggle
    assert "theme-toggle-label-full" in toggle
    assert "theme-toggle-label-short" in toggle
    assert "event.preventDefault();" in toggle

    css = _read(FRONTEND / "shell.css")
    assert ".theme-toggle-sun { display: none; }" in css
    assert ".theme-toggle.is-dark .theme-toggle-moon { display: none; }" in css
    assert ".theme-toggle.is-dark .theme-toggle-sun { display: inline-block; }" in css
    mobile = css.split("@media (max-width: 560px)", 1)[1].split("\n}\n", 1)[0]
    assert ".theme-toggle-label-full { display: none; }" in mobile
    assert ".theme-toggle-label-short { display: inline; }" in mobile


def test_theme_script_updates_labels_and_persists_across_pages():
    script = _read(STATIC / "js" / "theme.js")
    assert 'var label = dark ? "Light mode" : "Dark mode";' in script
    assert 'var shortLabel = dark ? "Light" : "Dark";' in script
    assert 'button.setAttribute("aria-label", label);' in script
    assert "fullLabel.textContent = label;" in script
    assert "shortLabelNode.textContent = shortLabel;" in script
    assert "button.classList.toggle(\"is-dark\", dark);" in script
    assert "localStorage.setItem(STORAGE_KEY, theme);" in script
    assert "document.cookie = COOKIE_NAME + \"=\" + theme + \"; path=/; max-age=31536000; SameSite=Lax\";" in script
    assert "alalai-theme-change" in script
    assert 'event.target.closest("[data-theme-toggle]")' in script
    assert "if (event.defaultPrevented) return;" in script

    base = _read(TEMPLATES / "base.html")
    early_script = base.split("<script>", 1)[1].split("</script>", 1)[0]
    assert "localStorage.getItem(\"alalai-theme\")" in early_script
    assert "document.documentElement.classList.toggle(\"theme-dark\", dark)" in early_script
    assert base.index("<script>") < base.index("vendor/bootstrap/bootstrap.min.css")
    assert "request.cookies.get('alalai_theme')" in base
    assert "theme.js', v='theme-2'" in base

    macro = _read(TEMPLATES / "_theme_toggle.html")
    assert "theme-toggle-label-full" in macro and "theme-toggle-label-short" in macro
    assert "data-theme-toggle" in macro


def test_dark_cookie_is_applied_server_side_before_paint(anonymous_client):
    anonymous_client.set_cookie("alalai_theme", "dark")
    html = anonymous_client.get("/login").get_data(as_text=True)
    assert re.search(r'<html[^>]*\bdata-theme="dark"', html)
    assert 'class="theme-dark dark-mode"' in html


# ---------- shared fixed header geometry and dark mode ----------

def test_shared_header_is_fixed_and_offsets_sidebar_and_content():
    shell = _read(FRONTEND / "shell.css")
    assert ":root { --react-sidebar-width: 264px; --app-header-height: 56px; --header-h: 56px; }" in shell
    assert "body.has-sidebar { padding-left: var(--react-sidebar-width) !important; padding-top: var(--app-header-height) !important; }" in shell
    header_rule = shell.split(".app-header {", 1)[1].split("}", 1)[0]
    assert "position: fixed;" in header_rule
    assert "height: var(--app-header-height);" in header_rule
    assert "z-index: 90;" in header_rule
    sidebar_rule = shell.split(".app-sidebar {", 1)[1].split("}", 1)[0]
    assert "position: fixed;" in sidebar_rule
    assert "top: var(--app-header-height);" in sidebar_rule
    assert "width: var(--react-sidebar-width);" in sidebar_rule
    collapsed = shell.split("body.has-sidebar.sidebar-collapsed {", 1)[1].split("}", 1)[0]
    assert "--react-sidebar-width: 72px;" in collapsed
    assert "padding-left: 72px !important;" in collapsed
    assert ".app-sidebar.is-collapsed {\n    width: 72px;" in shell
    mobile = shell.split("@media (max-width: 1120px)", 1)[1].split("@media (max-width: 760px)", 1)[0]
    assert "body.has-sidebar { padding-left: 0 !important; }" in mobile
    assert ".app-menu-button { display: grid; }" in mobile
    assert ".app-header .app-account-name" not in shell
    assert ".app-sidebar.is-collapsed .app-account-chevron { display: none; }" in shell
    assert "@media (min-width: 1121px)" in shell
    assert "html body.chat-mode #main-content,\nhtml body.chat-mode main {\n  height: calc(100dvh - var(--app-header-height, 56px));" in _read(CSS / "interview-layout.css")
    assert "height: calc(100dvh - var(--app-header-height, 56px));" in _read(CSS / "interview-layout.css").split("html body.chat-mode .studio-chat.chat.wrap {", 1)[1].split("}", 1)[0]
    assert "calc(100dvh - 52px)" not in _read(CSS / "ux-polish.css")
    assert "padding-top: 0 !important;" in _read(CSS / "ux-polish.css").split("body.admin-login {", 1)[1].split("}", 1)[0]
    shell_print = shell.split("@media print {", 1)[1].split("@media (min-width: 1121px)", 1)[0]
    assert ".app-header" in shell_print and ".app-sidebar" in shell_print
    assert "padding-top: 0 !important;" in shell_print


def test_dark_theme_styles_the_shared_header():
    dark = _read(CSS / "theme-dark.css")
    header = dark.split('html[data-theme="dark"] .app-header {', 1)[1].split("}", 1)[0]
    assert "border-bottom-color: #263244;" in header
    assert "background: rgba(17, 24, 34, .96);" in header
    assert 'html[data-theme="dark"] .theme-toggle {' in dark
    assert 'html[data-theme="dark"] .app-menu-button {' in dark
    assert "app-mobilebar" not in dark and "app-mobile-user" not in dark


def test_built_react_assets_contain_the_shared_header_and_toggle():
    built_js = _read(STATIC / "react" / "app.js")
    built_css = _read(STATIC / "react" / "app.css")
    for token in ("app-header", "data-theme-toggle", "Dark mode", "Light mode", "theme-toggle-label-short"):
        assert token in built_js, token
    assert "chat-welcome-theme" not in built_js
    assert "app-mobilebar" not in built_js
    assert "--app-header-height:56px" in built_css
    assert ".app-header{z-index:90" in built_css
    assert ".theme-toggle-label-short" in built_css
    assert ".theme-toggle.is-dark .theme-toggle-sun" in built_css
    assert "chat-welcome-theme" not in built_css
    assert "app-mobilebar" not in built_css


# ---------- every logged-in page uses the shared shell without duplicate toggles ----------

def test_every_logged_in_page_uses_the_shared_header(client):
    start_html = client.post(
        "/troubleshoot",
        data={
            "problem": "wifi keeps disconnecting",
            "device_kind": "laptop",
            "device_brand": "general",
            "device_model": "Test laptop",
        },
        follow_redirects=True,
    ).get_data(as_text=True)
    assert "Troubleshooting" in start_html

    with client.application.app_context():
        session_row = TroubleshootingSession.query.order_by(TroubleshootingSession.id.desc()).first()
        assert session_row is not None
        session_id = session_row.id
        user = db.session.get(User, session_row.user_id)
        db.session.add(Device(user_id=user.id, name="Test PC", device_type="Desktop"))
        db.session.commit()

    user_pages = [
        "/",
        "/learn",
        "/dashboard/history",
        "/dashboard/devices",
        "/dashboard/devices/add",
        "/account/profile",
        "/account/settings",
        "/help",
        "/privacy",
        "/troubleshoot/interview",
        "/troubleshoot/report",
        f"/dashboard/session/{session_id}",
        f"/dashboard/session/{session_id}/conversation",
        f"/dashboard/session/{session_id}/report",
    ]
    _walk_to_end(client)
    user_pages.extend(["/troubleshoot/interview", "/troubleshoot/report"])

    for url in user_pages:
        response = client.get(url)
        html = response.get_data(as_text=True)
        assert response.status_code == 200, url
        assert _shell_props(html)["authenticated"] is True, url
        assert 'id="react-shell"' in html, url
        assert "data-theme-toggle" not in html, url
        assert 'class="theme-toggle' not in html, url
        if url == "/troubleshoot/interview":
            assert "Start over" in html, url

    with client.application.app_context():
        admin = User(name="Admin", email="admin-theme@example.com", role="ADMIN")
        admin.set_password("password123")
        db.session.add(admin)
        db.session.commit()
    client.post("/login", data={"email": "admin-theme@example.com", "password": "password123"})
    admin_pages = [
        "/admin", "/admin/users", "/admin/sessions", "/admin/feedback", "/admin/knowledge",
        "/admin/knowledge/network", "/admin/error-cases", "/admin/knowledge/files",
        "/admin/ai", "/admin/audit",
    ]
    for url in admin_pages:
        response = client.get(url)
        html = response.get_data(as_text=True)
        assert response.status_code == 200, url
        assert _shell_props(html)["authenticated"] is True, url
        assert _shell_props(html)["admin"] is True, url
        assert "data-theme-toggle" not in html, url
        assert 'class="theme-toggle' not in html, url
