import json
import re
from datetime import datetime, timezone
from functools import lru_cache
from pathlib import Path
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parents[1]


def now():
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


@lru_cache(maxsize=None)
def config(name):
    return json.loads((ROOT / "config" / f"{name}.json").read_text("utf8"))


def matches(text, alias):
    if not alias:
        return False
    pattern = re.escape(alias.casefold())
    if alias[0].isascii() and alias[0].isalnum():
        pattern = r"(?<![a-z0-9])" + pattern
    if alias[-1].isascii() and alias[-1].isalnum():
        pattern += r"(?![a-z0-9])"
    return re.search(pattern, text.casefold()) is not None


def public_url(value):
    try:
        parts = urlsplit(value or "")
        if (parts.scheme == "https" and parts.hostname and "." in parts.hostname
                and parts.port in (None, 443) and not parts.username and not parts.password
                and not parts.query and not re.search(r"[\s\\<>]", value)):
            return value
    except (ValueError, TypeError):
        pass
    return None
