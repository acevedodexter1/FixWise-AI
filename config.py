import os
from dotenv import load_dotenv

load_dotenv()

_DEV_SECRET_KEY = "dev-only-change-me"  # only ever used when FLASK_DEBUG is on
_WEAK_SECRET_KEYS = {"", _DEV_SECRET_KEY, "changeme", "change-me", "secret", "your-secret-key"}
_MIN_SECRET_LENGTH = 32


def env_flag(name, default=False, env=None):
    """True for 1/true/yes/on (any case); anything else is False."""
    env = os.environ if env is None else env
    return env.get(name, "1" if default else "0").strip().lower() in ("1", "true", "yes", "on")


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
    SQLALCHEMY_DATABASE_URI = os.getenv(
        "DATABASE_URL", "mysql+pymysql://root:@localhost/fixwise_ai"
    )
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    MAX_CONTENT_LENGTH = 5 * 1024 * 1024  # 5 MB upload limit (for screenshots later)

    # AI (any OpenAI-compatible provider). Leave AI_API_KEY empty to use keyword matching only.
    AI_API_KEY = os.getenv("AI_API_KEY") or os.getenv("OPENAI_API_KEY", "")
    AI_BASE_URL = os.getenv("AI_BASE_URL", "")
    AI_MODEL = os.getenv("AI_MODEL", "")
    # Reading screenshots needs a model that accepts images. Leave empty to reuse AI_MODEL.
    AI_VISION_MODEL = os.getenv("AI_VISION_MODEL", "")

    # Optional SMTP delivery for time-limited password reset links.
    SMTP_HOST = os.getenv("SMTP_HOST", "")
    SMTP_PORT = int(os.getenv("SMTP_PORT", "587"))
    SMTP_USER = os.getenv("SMTP_USER", "")
    SMTP_PASSWORD = os.getenv("SMTP_PASSWORD", "")
    SMTP_USE_SSL = env_flag("SMTP_USE_SSL")
    MAIL_DEFAULT_SENDER = os.getenv("MAIL_DEFAULT_SENDER", "")
    PUBLIC_BASE_URL = os.getenv("PUBLIC_BASE_URL", "")
