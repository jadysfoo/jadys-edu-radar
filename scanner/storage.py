"""Immutable JSON objects and a single atomic manifest switch."""
import hashlib
import json
import os
import re
import tempfile
from collections import Counter, defaultdict
from datetime import datetime, timedelta
from pathlib import Path

from jsonschema import Draft202012Validator
from .common import ROOT, config


def encode(obj):
    return (json.dumps(obj, sort_keys=True, ensure_ascii=False, separators=(",", ":")) + "\n").encode()


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def atomic(path, raw):
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False, suffix=".tmp") as temp:
        temp.write(raw)
        temp.flush()
        os.fsync(temp.fileno())
    try:
        os.replace(temp.name, path)
    finally:
        Path(temp.name).unlink(missing_ok=True)


def put(root, group, obj):
    raw = encode(obj)
    key = f"{group}/{digest(raw)}.json"
    path = root / key
    if not path.exists():
        atomic(path, raw)
    return key


def read(root, key):
    raw = (root / key).read_bytes()
    if digest(raw) != Path(key).stem:
        raise ValueError(f"Integrity check failed for {key}")
    return json.loads(raw)


def load(root):
    path = root / "manifest.json"
    return json.loads(path.read_bytes()) if path.exists() else None


OBJECT_PATH = re.compile(r"(?:[a-z_]+/)+[0-9a-f]{64}\.json\Z")


def compact(root, *manifests):
    """Remove only unreferenced objects written by this content-addressed store."""
    def paths(value):
        if isinstance(value, dict):
            for child in value.values():
                yield from paths(child)
        elif isinstance(value, list):
            for child in value:
                yield from paths(child)
        elif isinstance(value, str) and OBJECT_PATH.fullmatch(value):
            yield value
    retained = {path for manifest in manifests if manifest for path in paths(manifest)}
    for path in root.rglob("*.json"):
        key = path.relative_to(root).as_posix()
        if OBJECT_PATH.fullmatch(key) and key not in retained:
            path.unlink()


def records(root, manifest):
    return {r["id"]:r for key in manifest["shards"].values() for r in read(root,key)} if manifest else {}


def validator(name):
    schema = json.loads((ROOT/"schemas"/f"{name}.schema.json").read_bytes())
    return Draft202012Validator(schema, format_checker=Draft202012Validator.FORMAT_CHECKER)


def visible(record):
    return record["status"] == "active" and record["safety"]["status"] in {"no_known_risk","parent_guidance"}


def diverse(rows, limit):
    buckets = defaultdict(list)
    for row in rows:
        buckets[row["subjects"][0]].append(row["id"])
    result = []
    while buckets and len(result) < limit:
        for group in list(buckets):
            result.append(buckets[group].pop(0))
            if not buckets[group]:
                del buckets[group]
            if len(result) == limit:
                break
    return result


FACETS = {"subjects":"subjects","education_stages":"stages","grades":"grades","resource_types":"resource_types",
          "content_languages":"languages","education_systems":"education_systems"}


def publish(root, rows, state, report, previous=None):
    stamp = report["timestamp"]
    yesterday = read(root, previous["recommendations"]) if previous else {}
    last_report = read(root, previous["latest_update"]) if previous else {}
    history = dict(previous["history"]) if previous else {}
    valid = validator("resource")
    for record in rows.values():
        valid.validate(record)
    active = sorted((r for r in rows.values() if visible(r)), key=lambda r:(-r["quality"]["score"],r["id"]))
    counts = {}
    indexes = {}
    def pages(group, ids):
        return [put(root, "indexes/"+group, ids[n:n+64]) for n in range(0,len(ids),64)]
    indexes["all"] = pages("all",[r["id"] for r in active])
    for field, catalog in FACETS.items():
        groups = {k:[] for k in config(catalog)}
        for r in active:
            for k in r[field]:
                groups.setdefault(k,[]).append(r["id"])
        counts[field] = {k:len(v) for k,v in groups.items()}
        indexes[field] = {k:pages(field,v) for k,v in groups.items()}
    shards = defaultdict(list)
    for identity,row in sorted(rows.items()):
        shards[str(int(identity) % 256)].append(row)
    shard_paths = {k:put(root,"resources",v) for k,v in shards.items()}
    prior = set(yesterday.get("daily",[]))
    safe = [r for r in active if r["safety"]["status"] == "no_known_risk"]
    featured = diverse(sorted(safe,key=lambda r:r["id"] in prior),12)
    week = (datetime.fromisoformat(stamp)-timedelta(days=7)).date().isoformat()
    popular = [r for r in safe if r["updated_at"][:10] >= week]
    featured_data = dict(daily=featured, trending=diverse(popular,10),
                         essential=diverse([r for r in safe if r["quality"]["score"] >= 80],10),
                         newest=[r["id"] for r in sorted(active,key=lambda r:r["discovered_at"],reverse=True)[:20]])
    date = stamp[:10]
    today = list(report["added_ids"])
    if last_report.get("date") == date:
        today = list(dict.fromkeys(last_report["today_added_ids"] + today))
    report.update(date=date,total_resources=len(active),today_added_ids=today,subjects=counts["subjects"],
                  education_stages=counts["education_stages"],recommendations=featured)
    validator("update").validate(report)
    latest = put(root,"updates",report)
    history[stamp] = latest
    manifest = dict(schema_version="1.0",skill_compatibility="1.x",data_version=stamp,updated_at=stamp,
                    last_successful_scan=stamp,total_resources=len(active),shards=shard_paths,
                    indexes=indexes,statistics=put(root,"statistics",counts),
                    recommendations=put(root,"recommendations",featured_data),latest_update=latest,history=history,
                    state=put(root,"state",state),integrity="sha256-filename")
    validate(root,manifest)
    atomic(root/"manifest.json",encode(manifest))
    compact(root,manifest,previous)
    return manifest


def validate(root, manifest):
    validator("manifest").validate(manifest)
    catalog = records(root,manifest)
    active = {i for i,r in catalog.items() if visible(r)}
    if len(active) != manifest["total_resources"]:
        raise ValueError("Active resource count mismatch")
    check = validator("resource")
    for key, path in manifest["shards"].items():
        shard = read(root,path)
        if len({r["id"] for r in shard}) != len(shard) or any(str(int(r["id"]) % 256) != key for r in shard):
            raise ValueError("Invalid shard assignment")
        for r in shard:
            check.validate(r)
    stats = read(root,manifest["statistics"])
    indexes = manifest["indexes"]
    def check_pages(pages, expected):
        ids = [i for page in pages for i in read(root,page)]
        if len(ids) != len(expected) or set(ids) != expected:
            raise ValueError("Search index mismatch")
    check_pages(indexes["all"],active)
    for field in FACETS:
        for k,pages in indexes[field].items():
            expected = {i for i in active if k in catalog[i][field]}
            check_pages(pages,expected)
            if stats[field][k] != len(expected):
                raise ValueError("Statistics mismatch")
    recs = read(root,manifest["recommendations"])
    if any(i not in active for group in recs.values() for i in group):
        raise ValueError("Invalid recommendation")
    read(root,manifest["state"])
    validator("update").validate(read(root,manifest["latest_update"]))
    for path in manifest["history"].values():
        read(root,path)
