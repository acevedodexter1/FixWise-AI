"""Google sign-in using the OAuth 2.0 authorization-code flow.

Only the standard library is used. The browser never supplies an identity token:
the one-time code is exchanged server-side at Google, the profile is read directly
from Google's userinfo endpoint over HTTPS, and a random state value stops login
CSRF. Nothing here accepts a token or an email from a form field as proof of identity.
"""
import json
import urllib.error
import urllib.parse
import urllib.request

from flask import current_app

AUTH_ENDPOINT = "https://accounts.google.com/o/oauth2/v2/auth"
TOKEN_ENDPOINT = "https://oauth2.googleapis.com/token"
USERINFO_ENDPOINT = "https://www.googleapis.com/oauth2/v3/userinfo"


class GoogleAuthError(RuntimeError):
    """Google sign-in could not be completed; safe to show to the user."""


def configured():
    cfg = current_app.config
    return bool(cfg.get("GOOGLE_CLIENT_ID") and cfg.get("GOOGLE_CLIENT_SECRET"))


def domains():
    configured_domains = tuple(
        str(item).strip().lower().lstrip("@")
        for item in current_app.config.get("WORKSPACE_DOMAINS", ("nemsu.edu.ph",))
        if str(item).strip()
    )
    # Personal Gmail accounts are valid for this app alongside configured organizations.
    return tuple(dict.fromkeys((*configured_domains, "gmail.com")))


def domain_labels():
    return ", ".join("@" + item for item in domains())


def is_allowed_email(email):
    if not isinstance(email, str) or "@" not in email:
        return False
    domain = email.strip().lower().rsplit("@", 1)[1]
    return bool(domain) and domain in domains()


def authorize_url(state, redirect_uri):
    """Where to send the browser to choose a Google account."""
    if not configured():
        raise GoogleAuthError("Google sign-in is not configured yet.")
    return AUTH_ENDPOINT + "?" + urllib.parse.urlencode({
        "client_id": current_app.config["GOOGLE_CLIENT_ID"],
        "redirect_uri": redirect_uri,
        "response_type": "code",
        "scope": "openid email profile",
        "state": state,
        "prompt": "select_account",
        "access_type": "online",
    })


def _request(url, data=None, headers=None):
    request = urllib.request.Request(url, data=data, headers=headers or {})
    try:
        with urllib.request.urlopen(request, timeout=10) as response:
            return json.load(response)
    except (OSError, urllib.error.HTTPError, ValueError) as error:
        current_app.logger.warning("Google sign-in request failed: %s", type(error).__name__)
        raise GoogleAuthError("Google sign-in is temporarily unavailable. Please try again.") from error


def profile_from_code(code, redirect_uri):
    """Exchange a one-time code and return a verified, allowed Google identity."""
    if not configured():
        raise GoogleAuthError("Google sign-in is not configured yet.")
    token_data = _request(TOKEN_ENDPOINT, data=urllib.parse.urlencode({
        "client_id": current_app.config["GOOGLE_CLIENT_ID"],
        "client_secret": current_app.config["GOOGLE_CLIENT_SECRET"],
        "code": code,
        "redirect_uri": redirect_uri,
        "grant_type": "authorization_code",
    }).encode("utf-8"), headers={
        "Content-Type": "application/x-www-form-urlencoded",
        "Accept": "application/json",
    })
    token = token_data.get("access_token") if isinstance(token_data, dict) else None
    if not token:
        raise GoogleAuthError("Google did not confirm this sign-in. Please try again.")

    profile = _request(USERINFO_ENDPOINT, headers={
        "Authorization": "Bearer " + str(token), "Accept": "application/json",
    })
    if not isinstance(profile, dict) or profile.get("email_verified") is not True:
        raise GoogleAuthError("Your Google email is not verified. Use a verified Google account.")
    email = str(profile.get("email") or "").strip().lower()
    if not is_allowed_email(email):
        raise GoogleAuthError("Use an approved email account: " + domain_labels() + ".")
    hosted = str(profile.get("hd") or "").strip().lower()
    if hosted and hosted not in domains():
        raise GoogleAuthError("Use an approved email account: " + domain_labels() + ".")
    name = " ".join(str(profile.get("name") or "").split())[:100] or email.rsplit("@", 1)[0]
    return {"email": email, "name": name, "sub": str(profile.get("sub") or "")}
