"""Read-only GitHub client. Never attach GitHub credentials to external requests."""
import base64
import json
import logging
import os
import socket
import time
from email.utils import parsedate_to_datetime
from urllib.error import HTTPError, URLError
from urllib.parse import quote, urlencode, urlsplit
from urllib.request import HTTPRedirectHandler, Request, build_opener

LOG = logging.getLogger(__name__)


class RateLimit(Exception):
    pass


class OversizeMetadata(ValueError):
    """A public response exceeded the per-object memory budget."""


class SameHost(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        if urlsplit(newurl).netloc != "api.github.com" or urlsplit(newurl).scheme != "https":
            raise ValueError("Cross-origin redirect refused")
        return super().redirect_request(req, fp, code, msg, headers, newurl)


class GitHub:
    def __init__(self):
        token = os.getenv("GITHUB_TOKEN") or os.getenv("GH_TOKEN")
        self.headers = {"User-Agent": "Jadys-Edu-Radar/1", "Accept": "application/vnd.github+json"}
        if token:
            self.headers["Authorization"] = f"Bearer {token}"
        self.http = build_opener(SameHost())
        self.remaining = {}
        self.calls = 0
        self.last_search = 0
        self.search_interval = 2.1 if token else 6.1

    def get(self, path, *, missing=None):
        if not path.startswith("/") or path.startswith("//"):
            raise ValueError("Expected an API path")
        for attempt in range(4):
            try:
                request = Request("https://api.github.com" + path, headers=self.headers)
                self.calls += 1
                with self.http.open(request, timeout=20) as response:
                    self.remaining[response.headers.get("X-RateLimit-Resource", "core")] = response.headers.get("X-RateLimit-Remaining")
                    raw = response.read(10_000_001)
                    if len(raw) > 10_000_000:
                        raise OversizeMetadata("Metadata response too large")
                    return json.loads(raw)
            except HTTPError as exc:
                if exc.code in (404, 409, 410, 451):
                    return missing
                body = exc.read(2048).lower()
                limited = exc.code == 429 or (exc.code == 403 and
                          (exc.headers.get("X-RateLimit-Remaining") == "0" or
                           exc.headers.get("Retry-After") or b"rate limit" in body))
                if limited:
                    retry = exc.headers.get("Retry-After")
                    if retry and not retry.isdigit():
                        delay = max(1, parsedate_to_datetime(retry).timestamp() - time.time())
                    elif retry:
                        delay = int(retry)
                    elif exc.headers.get("X-RateLimit-Remaining") == "0":
                        delay = max(1, int(exc.headers.get("X-RateLimit-Reset", 0)) - time.time() + 1)
                    else:
                        delay = 60 * 2**attempt
                    if delay > 65 or attempt == 3:
                        raise RateLimit(f"Resume after {int(delay)} seconds") from None
                elif exc.code in (500, 502, 503, 504) and attempt < 3:
                    delay = 2**attempt
                else:
                    raise RuntimeError(f"GitHub HTTP {exc.code}") from None
            except (URLError, TimeoutError, socket.timeout):
                if attempt == 3:
                    raise RuntimeError("GitHub connection unavailable after four attempts") from None
                delay = 2**attempt
            LOG.info("Retry in %.0fs", delay)
            time.sleep(delay)

    def search(self, query, page, size):
        time.sleep(max(0, self.last_search + self.search_interval - time.monotonic()))
        self.last_search = time.monotonic()
        params = urlencode({"q": query, "sort": "updated", "order": "desc", "page": page, "per_page": size})
        result = self.get("/search/repositories?" + params)
        if result is None:
            raise RuntimeError("Search endpoint missing")
        return result

    def repo(self, identity):
        return self.get("/repositories/" + str(int(identity)))

    def evidence(self, repo):
        path = "/repos/" + quote(repo["full_name"], safe="/")
        try:
            readme = self.get(path + "/readme") or {}
        except OversizeMetadata:
            readme = {}
        body = base64.b64decode(readme.get("content") or "").decode("utf8", "replace")[:100_000]
        branch = quote(repo["default_branch"], safe="")
        tree_path = f"{path}/git/trees/{branch}"
        try:
            tree = self.get(tree_path + "?recursive=1") or {}
        except OversizeMetadata:
            try:
                tree = self.get(tree_path) or {}
            except OversizeMetadata:
                tree = {}
        files = [entry["path"] for entry in tree.get("tree", []) if entry["type"] == "blob"][:4000]
        try:
            release = self.get(path + "/releases/latest") or {}
        except OversizeMetadata:
            release = {}
        return body, files, {key: release.get(key) for key in ("tag_name", "published_at", "html_url")}
