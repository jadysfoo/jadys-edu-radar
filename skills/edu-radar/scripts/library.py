"""Private favorites and subscriptions. Run with --help for syntax."""
import argparse
import json
import os
from contextlib import contextmanager
from pathlib import Path
from fetch_data import Catalog, atomic
from search import accepts, search


def private_dir():
    return Path(os.environ.get("EDU_RADAR_PRIVATE_DIR",Path.home()/".local"/"share"/"edu-radar"))


@contextmanager
def library(root):
    root.mkdir(parents=True,exist_ok=True)
    path = root/"library.json"
    lock = root/".lock"
    guard = lock.open("x")
    try:
        with guard:
            data = json.loads(path.read_bytes()) if path.exists() else {"favorites":{},"subscriptions":{}}
            yield data
            atomic(path,json.dumps(data,ensure_ascii=False,indent=2).encode())
    finally:
        lock.unlink()


def changes(catalog, subscription):
    manifest = catalog.manifest
    reports = [catalog.get(path) for stamp,path in sorted(manifest["history"].items()) if stamp > subscription["since"]]
    result = {}
    for key in ("added_ids","updated_ids"):
        ids = dict.fromkeys(i for report in reports for i in report[key])
        result[key] = [i for i in ids if (row := catalog.record(i)) and accepts(row,subscription["filters"],manifest["updated_at"])]
    result["updated_ids"] = [i for i in result["updated_ids"] if i not in result["added_ids"]]
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--local",help="Read catalog from this local data/ directory")
    sub = parser.add_subparsers(dest="action",required=True)
    for verb in ("save","remove"):
        p = sub.add_parser(verb)
        p.add_argument("id")
        if verb == "save":
            p.add_argument("--folder",default="")
    sub.add_parser("list")
    for verb in ("subscribe","unsubscribe","check","ack"):
        p = sub.add_parser(verb)
        p.add_argument("name")
        if verb == "subscribe":
            p.add_argument("--filters",required=True)
        if verb == "ack":
            p.add_argument("timestamp")
    args = parser.parse_args()
    root = private_dir()
    with library(root) as data:
        favorites, subscriptions = data["favorites"],data["subscriptions"]
        result = {"saved":True}
        if args.action == "list":
            result = data
        elif args.action == "remove":
            favorites.pop(args.id,None)
        elif args.action == "unsubscribe":
            subscriptions.pop(args.name,None)
        else:
            catalog = Catalog(args.local)
            stamp = catalog.manifest["updated_at"]
            if args.action == "save":
                record = catalog.record(args.id)
                if not record or record["status"] != "active":
                    raise ValueError("Resource unavailable")
                favorites[args.id] = {"folder":args.folder}
            elif args.action == "subscribe":
                filters = json.loads(args.filters)
                search(catalog,filters,size=1)
                subscriptions[args.name] = {"since":stamp,"filters":filters}
            elif args.action == "check":
                subscription = subscriptions[args.name]
                result = dict(version=stamp,**changes(catalog,subscription))
                subscription["pending_ack"] = stamp
            elif args.action == "ack":
                subscription = subscriptions[args.name]
                if args.timestamp != subscription.get("pending_ack"):
                    raise ValueError("Acknowledge only a previously displayed snapshot")
                subscription["since"] = subscription.pop("pending_ack")
    print(json.dumps(result,ensure_ascii=False))


if __name__ == "__main__":
    main()
