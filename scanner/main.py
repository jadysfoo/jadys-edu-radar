import argparse
import logging
from datetime import datetime, timedelta
from pathlib import Path

from .analyze import analyze
from .common import ROOT, config, now
from .github_client import GitHub, RateLimit
from .links import check_link
from .storage import load, publish, read, records, validate

LOG = logging.getLogger(__name__)


def discover(client, state, report, budget):
    queries = config("search_queries")
    settings = config("settings")
    before = set(state["pending"])
    visited = set()
    for _ in range(budget):
        cursor = state["cursor"] % len(queries)
        page = state["page"]
        query = queries[cursor] + " fork:false archived:false size:>0"
        since = state["since"].get(str(cursor))
        if since:
            query += f" {state['axis']}:{since}..{report['timestamp'][:10]}"
        result = client.search(query,page,settings["page_size"])
        visited.add(cursor)
        report["keywords_checked"] = len(visited)
        for repo in result["items"]:
            identity = str(repo["id"])
            old = state["seen"].get(identity,{})
            if old.get("updated") != repo["updated_at"]:
                state["pending"][identity] = repo["full_name"]
                if identity not in before:
                    report["new_candidates"] += 1
                    before.add(identity)
        more = len(result["items"]) == settings["page_size"] and page*settings["page_size"] < min(1000,result["total_count"])
        if result["incomplete_results"] or (more and page >= settings["max_pages"]):
            report["exceptions"].append(f"Query {cursor} returned a limited result window")
        if more and page < settings["max_pages"]:
            state["page"] += 1
        else:
            state["page"] = 1
            state["since"][str(cursor)] = report["timestamp"][:10]
            state["cursor"] = (cursor+1) % len(queries)
            if state["cursor"] == 0:
                state["axis"] = "created" if state["axis"] == "pushed" else "pushed"


def scan(client, root, queries, candidates, weekly=False, timestamp=None):
    stamp = timestamp or now()
    previous = load(root)
    rows = records(root,previous)
    state = read(root,previous["state"]) if previous else dict(cursor=0,page=1,since={},axis="pushed",pending={},seen={},weekly_cursor=None)
    report = dict(timestamp=stamp,mode="weekly" if weekly else "daily",keywords_checked=0,checked=0,
                  new_candidates=0,added_ids=[],updated_ids=[],unavailable_ids=[],review_count=0,exceptions=[],
                  scan_complete=False,rate_limited=False)
    seen = state["seen"]
    reviewed = 0
    for identity in config("review_holds"):
        if identity in rows:
            del rows[identity]
            report["updated_ids"].append(identity)
            seen[identity]["result"] = "curation_hold"
    try:
        if not weekly and len(state["pending"]) < candidates*3:
            discover(client,state,report,queries)
        ids = sorted(rows,key=lambda i:(seen.get(i,{}).get("checked",""),i))
        if weekly:
            ids = sorted(rows,key=int)
            cursor = int(state.get("weekly_cursor") or 0)
            ids = [i for i in ids if int(i)>cursor] + [i for i in ids if int(i)<=cursor]
            selected = ids[:candidates]
        else:
            due = (datetime.fromisoformat(stamp) - timedelta(days=config("settings")["refresh_days"])).isoformat()
            refresh = [i for i in ids if seen.get(i,{}).get("checked","") < due][:min(config("settings")["recheck_batch"], max(1,candidates//4))]
            selected = list(dict.fromkeys(refresh + list(state["pending"])))[:candidates]
        for identity in selected:
            old = rows.get(identity)
            repo = client.repo(identity)
            report["checked"] += 1
            if not repo:
                if old:
                    old.update(status="temporarily_unavailable",last_checked_at=stamp)
                    report["unavailable_ids"].append(identity)
                result = "unavailable"
            elif not weekly and old and old["status"] == "active" and seen.get(identity,{}).get("updated") == repo["updated_at"]:
                result = "unchanged"
            else:
                body, files, release = client.evidence(repo)
                first = old["discovered_at"] if old else seen.get(identity,{}).get("first")
                record, result = analyze(repo,body,files,release,stamp,first)
                if record:
                    if weekly:
                        for link in record["external_resources"]:
                            link["availability"] = check_link(link["url"])
                    stable = lambda item: {k:v for k,v in item.items() if k != "last_checked_at"}
                    if not first:
                        report["added_ids"].append(identity)
                    elif not old or stable(old) != stable(record):
                        report["updated_ids"].append(identity)
                    rows[identity] = record
                else:
                    report["review_count"] += 1
                    if old:
                        del rows[identity]
                        report["updated_ids"].append(identity)
            seen[identity] = {"updated":repo["updated_at"] if repo else None,"checked":stamp,"result":result,
                              "first": (rows.get(identity) or old or {}).get("discovered_at") or seen.get(identity,{}).get("first")}
            state["pending"].pop(identity,None)
            reviewed += 1
            if weekly:
                state["weekly_cursor"] = identity
            if reviewed % 25 == 0:
                LOG.info("Checked %d candidates, accepted %d new",reviewed,len(report["added_ids"]))
        report["scan_complete"] = (len(selected)==len(rows) if weekly else not state["pending"] and len(state["since"])==len(config("search_queries"))) and not report["exceptions"]
    except RateLimit as exc:
        report["exceptions"].append(str(exc))
        report["rate_limited"] = True
        if not reviewed and not report["keywords_checked"]:
            raise
    report["updated_ids"] = list(dict.fromkeys(report["updated_ids"]))
    report.update(api_remaining=client.remaining,api_requests=client.calls,pending=len(state["pending"]),
                  added=len(report["added_ids"]),updated=len(report["updated_ids"]),unavailable=len(report["unavailable_ids"]))
    return publish(root,rows,state,report,previous)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("mode",choices=["daily","weekly","validate"])
    parser.add_argument("--queries",type=int,default=config("settings")["query_batch"])
    parser.add_argument("--candidates",type=int,default=config("settings")["candidate_batch"])
    parser.add_argument("--data",type=Path,default=ROOT/"data")
    args = parser.parse_args()
    logging.basicConfig(level=logging.INFO,format="%(asctime)s %(message)s")
    if args.mode == "validate":
        validate(args.data,load(args.data))
        return
    if args.queries < 0 or args.candidates <= 0:
        parser.error("Invalid scan budget")
    args.data.mkdir(parents=True,exist_ok=True)
    lock = args.data/".scan-lock"
    guard = lock.open("x")
    try:
        with guard:
            result = scan(GitHub(),args.data,args.queries,args.candidates,args.mode=="weekly")
            LOG.info("Public resources %s, manifest version %s",result["total_resources"],result["data_version"])
    finally:
        lock.unlink()


if __name__ == "__main__":
    main()
