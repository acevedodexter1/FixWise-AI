import os
from urllib.parse import urlparse

from dotenv import load_dotenv

load_dotenv()

_DEV_SECRET_KEY = "dev-only-change-me"  # only ever used when FLASK_DEBUG is on
_WEAK_SECRET_KEYS = {"", _DEV_SECRET_KEY, "changeme", "change-me", "secret", "your-secret-key"}
_MIN_SECRET_LENGTH = 32


def env_flag(name, default=False, env=None):
    """True for 1/true/yes/on (any case); anything else is False."""
    env = os.environ if env is None else env
    return env.get(name, "1" if default else "0").strip().lower() in ("1", "true", "yes", "on")


def validate_ai_base_url(value, env=None):
    """Reject an AI endpoint that would leak credentials or send a key over plain HTTP."""
    value = (value or "").strip()
    if not value:
        return  # the provider's own default endpoint is fine
    env = os.environ if env is None else env
    parsed = urlparse(value)
    if parsed.scheme not in ("http", "https") or not parsed.hostname:
        raise RuntimeError("AI_BASE_URL must be a full http(s) URL with a host.")
    if parsed.username or parsed.password:
        raise RuntimeError("AI_BASE_URL must not contain a username or password. Put secrets in AI_API_KEY.")
    if parsed.query or parsed.fragment:
        raise RuntimeError("AI_BASE_URL must not contain a query string or fragment; use headers for the key.")
    if parsed.scheme == "http" and parsed.hostname not in ("localhost", "127.0.0.1", "::1"):
        if not env_flag("AI_ALLOW_INSECURE_BASE_URL", env=env):
            raise RuntimeError(
                "AI_BASE_URL must use https. For a local test endpoint only, set AI_ALLOW_INSECURE_BASE_URL=1."
            )


def resolve_secret_key(env=None):
    """Return SECRET_KEY from the environment.

    Debug mode (FLASK_DEBUG=1) may fall back to a throwaway development key.
    Otherwise a missing, well-known or short key stops startup instead of running insecurely.
    """
    env = os.environ if env is None else env
    key = env.get("SECRET_KEY", "").strip()
    weak = key in _WEAK_SECRET_KEYS or len(key) < _MIN_SECRET_LENGTH
    if not weak:
        return key
    if env_flag("FLASK_DEBUG", env=env):
        return key or _DEV_SECRET_KEY
    raise RuntimeError(
        "SECRET_KEY is missing, too short (need at least 32 characters) or still the default. "
        "Set a strong value in .env or the server environment, for example: "
        'python -c "import secrets; print(secrets.token_hex(32))". '
        "For local development only, set FLASK_DEBUG=1 to allow a temporary key."
    )


class Config:
    DEBUG = env_flag("FLASK_DEBUG")
    SECRET_KEY = resolve_secret_key()
    _database_url = os.getenv("DATABASE_URL", "mysql+pymysql://root:@localhost/fixwise_ai").strip()
    # Render Postgres provides `postgresql://`; use the explicitly installed psycopg v3 driver.
    if _database_url.startswith("postgres://"):
        _database_url = "postgresql+psycopg://" + _database_url[len("postgres://"):]
    elif _database_url.startswith("postgresql://"):
        _database_url = "postgresql+psycopg://" + _database_url[len("postgresql://"):]
    SQLALCHEMY_DATABASE_URI = _database_url
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    SQLALCHEMY_ENGINE_OPTIONS = {"pool_pre_ping": True}
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = "Lax"
    SESSION_COOKIE_SECURE = env_flag("SESSION_COOKIE_SECURE", default=bool(os.getenv("RENDER")))
    MAX_CONTENT_LENGTH = 5 * 1024 * 1024  # 5 MB upload limit (for screenshots later)
    # User-facing timestamps (history, reports) are shown in this timezone.
    APP_TIMEZONE = os.getenv("APP_TIMEZONE", "Asia/Manila")

    # AI (any OpenAI-compatible provider). Leave AI_API_KEY empty to use keyword matching only.
    AI_API_KEY = os.getenv("AI_API_KEY") or os.getenv("OPENAI_API_KEY", "")
    AI_BASE_URL = os.getenv("AI_BASE_URL", "")
    # A default avoids a valid key being paired with an empty model name on a fresh install.
    # Any OpenAI-compatible provider can override both values in .env.
    AI_MODEL = os.getenv("AI_MODEL", "gpt-4o-mini")
    # Reading screenshots needs a model that accepts images. Leave empty to reuse AI_MODEL.
    AI_VISION_MODEL = os.getenv("AI_VISION_MODEL", "")

    # Google Workspace sign-in. Add these to .env when the Google Cloud OAuth client is ready.
    # Until then, local password login is kept as a clearly temporary fallback.
    GOOGLE_CLIENT_ID = os.getenv("GOOGLE_CLIENT_ID", "").strip()
    GOOGLE_CLIENT_SECRET = os.getenv("GOOGLE_CLIENT_SECRET", "").strip()
    WORKSPACE_DOMAINS = tuple(sorted({
        item.strip().lower().lstrip("@")
        for item in os.getenv("WORKSPACE_DOMAINS", "nemsu.edu.ph").split(",") if item.strip()
    }))
    LOCAL_LOGIN_ENABLED = env_flag("LOCAL_LOGIN_ENABLED", default=not bool(GOOGLE_CLIENT_ID))

    # Optional SMTP delivery for time-limited password reset links.
    SMTP_HOST = os.getenv("SMTP_HOST", "")
    SMTP_PORT = int(os.getenv("SMTP_PORT", "587"))
    SMTP_USER = os.getenv("SMTP_USER", "")
    SMTP_PASSWORD = os.getenv("SMTP_PASSWORD", "")
    SMTP_USE_SSL = env_flag("SMTP_USE_SSL")
    MAIL_DEFAULT_SENDER = os.getenv("MAIL_DEFAULT_SENDER", "")
    PUBLIC_BASE_URL = os.getenv("PUBLIC_BASE_URL", "")
