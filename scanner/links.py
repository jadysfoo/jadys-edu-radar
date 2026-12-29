"""Weekly availability checks use only operator-configured HTTPS hosts."""
from urllib.error import HTTPError, URLError
from urllib.parse import urlsplit
from urllib.request import HTTPRedirectHandler, Request, build_opener
from .common import config, public_url


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, *args):
        return None


def check_link(url):
    if not public_url(url) or urlsplit(url).hostname not in config("settings")["link_hosts"]:
        return "unverified"
    try:
        with build_opener(NoRedirect()).open(Request(url,method="HEAD",headers={"User-Agent":"Jadys-Edu-Radar/1"}),timeout=5) as response:
            return "reachable" if response.status < 300 else "unverified"
    except HTTPError as exc:
        if exc.code in (404,410):
            return "unavailable"
        return "unverified"
    except (URLError,TimeoutError,OSError):
        return "unverified"
