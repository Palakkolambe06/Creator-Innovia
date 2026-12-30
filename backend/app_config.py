"""Explicit local vs HTTPS hosted configuration. No secrets are logged."""
import os
from pathlib import Path
from urllib.parse import urlsplit
from dotenv import load_dotenv

_render = os.getenv("RENDER", "").lower() == "true"
_mode = os.getenv("APP_ENV", "production" if _render else "local").strip().lower()
if _mode not in ("local", "production") or (_render and _mode != "production"):
    raise RuntimeError("APP_ENV must be local or production; Render requires production.")
PRODUCTION = _mode == "production"
if not PRODUCTION:
    # A selected local configuration file is authoritative, including SMTP variables.
    selected = os.getenv("CREATOR_INNOVIA_ENV_FILE")
    load_dotenv(Path(selected or Path(__file__).with_name(".env")), override=bool(selected))

if PRODUCTION:
    public = (os.getenv("PUBLIC_BASE_URL") or os.getenv("RENDER_EXTERNAL_URL") or "").strip().rstrip("/")
    parts = urlsplit(public)
    if (parts.scheme != "https" or not parts.hostname or parts.username or parts.password or
            parts.path or parts.query or parts.fragment or parts.port not in (None, 443) or
            parts.hostname in ("localhost", "127.0.0.1", "::1")):
        raise RuntimeError("Set PUBLIC_BASE_URL to the exact public HTTPS origin, or use Render's automatic origin.")
    PUBLIC_BASE_URL = public
    ALLOWED_HOSTS = [parts.hostname]
    ORIGINS = [public]
    if len(os.getenv("EMAIL_OTP_SECRET", "")) < 32:
        raise RuntimeError("Production requires a persistent random EMAIL_OTP_SECRET (32+ characters).")
else:
    PUBLIC_BASE_URL = "http://127.0.0.1:8000"
    ALLOWED_HOSTS = ["127.0.0.1", "localhost"]
    ORIGINS = ["http://127.0.0.1:8000", "http://localhost:8000"]
