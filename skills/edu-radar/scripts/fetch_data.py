"""Read public catalog objects on demand. No credentials or third-party code."""
import hashlib
import json
import os
import re
import tempfile
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

BASE = "https://raw.githubusercontent.com/jadysfoo/jadys-edu-radar/main/data/"
OBJECT = re.compile(r"(?:[a-z_]+/)+([0-9a-f]{64})\.json\Z")


def atomic(path, raw):
    path.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=path.parent,delete=False) as tmp:
        tmp.write(raw)
    try:
        os.replace(tmp.name,path)
    finally:
        Path(tmp.name).unlink(missing_ok=True)


def checked(raw, key):
    match = OBJECT.fullmatch(key)
    if not match or hashlib.sha256(raw).hexdigest() != match[1]:
        raise ValueError("Catalog object failed its integrity check")
    return json.loads(raw)


class Catalog:
    def __init__(self, local=None, cache=None):
        self.local = Path(local) if local else None
        self.cache = Path(cache or Path.home()/".cache"/"jadys-edu-radar")
        self.stale = False
        self.memory = {}
        self.previous = None
        if self.local:
            self.manifest = self.parse((self.local/"manifest.json").read_bytes())
            return
        saved = self.cache/"snapshot.json"
        prior = json.loads(saved.read_bytes()) if saved.exists() else {}
        headers = {"User-Agent":"edu-radar/1"}
        if prior.get("etag"):
            headers["If-None-Match"] = prior["etag"]
        try:
            with urlopen(Request(BASE+"manifest.json",headers=headers),timeout=15) as res:
                self.manifest = self.parse(res.read())
                self.previous = prior.get("manifest")
                atomic(saved,json.dumps(dict(manifest=self.manifest,previous=self.previous,
                                             etag=res.headers.get("ETag"))).encode())
        except (HTTPError,URLError,TimeoutError,OSError,ValueError) as exc:
            if "manifest" not in prior:
                raise
            self.stale = not isinstance(exc,HTTPError) or exc.code != 304
            self.manifest = self.parse(json.dumps(prior["manifest"]))
            self.previous = prior.get("previous")

    @staticmethod
    def parse(raw):
        data = json.loads(raw)
        if data["schema_version"] != "1.0" or data["integrity"] != "sha256-filename":
            raise ValueError("Unsupported catalog format")
        for field in ("shards","indexes","latest_update","data_version"):
            if field not in data:
                raise ValueError("Incomplete manifest")
        return data

    def get(self, key):
        if not OBJECT.fullmatch(key):
            raise ValueError("Invalid catalog path")
        if key in self.memory:
            return self.memory[key]
        if self.local:
            result = checked((self.local/key).read_bytes(),key)
        else:
            path = self.cache/key
            try:
                result = checked(path.read_bytes(),key)
            except (FileNotFoundError,ValueError):
                with urlopen(BASE+key,timeout=15) as response:
                    raw = response.read()
                result = checked(raw,key)
                atomic(path,raw)
        self.memory[key] = result
        return result

    def record(self, identity):
        shard = self.manifest["shards"].get(str(int(identity)%256))
        return next((r for r in self.get(shard) if r["id"] == identity),None) if shard else None
