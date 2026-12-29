"""Search a local or public manifest; stdout contains one bounded page of JSON."""
import argparse
import json
import re
from datetime import datetime, timedelta
from pathlib import Path
from urllib.error import URLError
from fetch_data import Catalog

FACETS = ("subjects","education_stages","grades","education_systems","resource_types","content_languages")
USAGE = ("direct_use","printable","online_demo","local_install","api_required","paid_api_required","account_required","developer_only","parent_guidance")


def token(text, word):
    pattern = re.escape(word.casefold())
    if word[0].isascii() and word[0].isalnum():
        pattern = r"(?<![a-z0-9])" + pattern
    if word[-1].isascii() and word[-1].isalnum():
        pattern += r"(?![a-z0-9])"
    return bool(re.search(pattern,text.casefold()))


def parse_query(text):
    lex = json.loads((Path(__file__).resolve().parents[1]/"assets"/"vocabulary.json").read_bytes())
    positive, *negative = re.split(r"不要|排除|排去|excluding|exclude |except ",text,maxsplit=1,flags=re.I)
    filters = {}
    topic_subjects = lex.pop("topic_subjects")
    for field, options in lex.items():
        hits = [k for k,aliases in options.items() if any(token(positive,a) for a in aliases)]
        if hits:
            filters[field] = hits
    if filters.get("topics"):
        filters["subjects"] = list(dict.fromkeys(filters.get("subjects",[]) + [topic_subjects[k] for k in filters["topics"]]))
    if negative:
        filters["exclude_terms"] = [k for k,aliases in lex["topics"].items() if any(token(negative[0],a) for a in aliases)]
        if re.search(r"20\s*[以內内]",negative[0]):
            filters["exclude_terms"].append("20以内加减法")
    match = re.search(r"(\d{1,2})\s*(?:[岁歲]|years? old)|(?:age[d]?|age:)\s*(\d{1,2})\b",positive,re.I)
    if match:
        filters["age"] = int(match[1] or match[2])
    for key,words in {"printable":["可打印","可列印","printable"],"direct_use":["直接在线","直接在線","直接線上","direct use","play online"],
                      "online_demo":["在线使用","在線使用","線上使用","play online"]}.items():
        if any(token(positive,a) for a in words):
            filters[key] = True
    if re.search(r"无需\s*api|無需\s*api|no api|不需要\s*api",positive,re.I):
        filters["api_required"] = False
    if re.search(r"不需要付[费費]\s*api|no paid api",positive,re.I):
        filters["paid_api_required"] = False
    recent = re.search(r"(?:最近|近|last )\s*(\d+)\s*(?:天|days?)",text,re.I)
    if recent:
        filters["days"] = int(recent[1])
    if text and not filters:
        filters["terms"] = [text.strip()]
    return filters


def accepts(row, filters, timestamp):
    if row["status"] != "active" or row["safety"]["status"] not in ("no_known_risk","parent_guidance"):
        return False
    for field in FACETS:
        if filters.get(field) and not set(filters[field]).intersection(row[field]):
            return False
    if not set(filters.get("topics",[])).issubset(row["knowledge_points"]):
        return False
    if row["quality"]["score"] < filters.get("min_score",0):
        return False
    if "age" in filters:
        if row["age_min"] is None or row["age_max"] is None or not row["age_min"] <= filters["age"] <= row["age_max"]:
            return False
    if any(k in filters and row["usage"].get(k) is not filters[k] for k in USAGE):
        return False
    if "days" in filters and datetime.fromisoformat(row["discovered_at"]) < datetime.fromisoformat(timestamp)-timedelta(days=filters["days"]):
        return False
    text = " ".join([row["full_name"],row["description"]["original"],*row["knowledge_points"],*row["tags"]])
    return all(token(text,t) for t in filters.get("terms",[])) and not any(token(text,t) for t in filters.get("exclude_terms",[]))


def search(catalog, filters, *, page=1, size=8, only_ids=None):
    if not (1 <= size <= 20 and page >= 1):
        raise ValueError("Page must be positive, page size 1–20")
    allowed = set(FACETS + USAGE + ("topics","min_score","age","days","terms","exclude_terms"))
    if unknown := set(filters)-allowed:
        raise ValueError("Unsupported filters: "+", ".join(sorted(unknown)))
    for field in FACETS + ("topics","terms","exclude_terms"):
        if field in filters and (not isinstance(filters[field],list) or not all(isinstance(t,str) and t for t in filters[field])):
            raise ValueError(f"{field} requires an array of strings")
    for field in USAGE:
        if field in filters and type(filters[field]) is not bool:
            raise ValueError(f"{field} requires true or false")
    for field in ("age","days","min_score"):
        if field in filters and (type(filters[field]) is not int or filters[field] < 0):
            raise ValueError(f"{field} requires a nonnegative integer")
    manifest = catalog.manifest
    indexes = manifest["indexes"]
    # A singleton index preserves global score order without materializing a union.
    choices = [indexes["all"]]
    for field in FACETS:
        keys = filters.get(field,[])
        if len(keys) == 1:
            choices.append(indexes[field].get(keys[0],[]))
    pages = min(choices,key=len)
    matched = 0
    items = []
    for path in pages:
        for identity in catalog.get(path):
            if only_ids is not None and identity not in only_ids:
                continue
            row = catalog.record(identity)
            if row and accepts(row,filters,manifest["updated_at"]):
                matched += 1
                if matched > page*size:
                    return items, True
                if matched > (page-1)*size:
                    items.append(row)
    return items, False


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("query",nargs="?",default="")
    parser.add_argument("--filters",default="{}",help="JSON with explicit search constraints")
    parser.add_argument("--local",help="Local data/ folder")
    parser.add_argument("--page",type=int,default=1)
    parser.add_argument("--size",type=int,default=8)
    parser.add_argument("--detail",help="Fetch one full record by GitHub ID")
    args = parser.parse_args()
    filters = parse_query(args.query)
    filters.update(json.loads(args.filters))
    catalog = Catalog(args.local)
    def run():
        if args.detail:
            return {"record":catalog.record(args.detail)}
        rows, more = search(catalog,filters,page=args.page,size=args.size)
        keys = ("id","full_name","github_url","description","education_stages","grades","age_min","age_max","resource_types","safety")
        return dict(filters=filters,page=args.page,has_more=more,
                    items=[{**{k:r[k] for k in keys},"score":r["quality"]["score"]} for r in rows])
    try:
        result = run()
    except (OSError,URLError,ValueError):
        if not catalog.previous:
            raise
        catalog.manifest = catalog.previous
        catalog.stale = True
        result = run()
    print(json.dumps(dict(version=catalog.manifest["data_version"],stale=catalog.stale,**result),ensure_ascii=False))


if __name__ == "__main__":
    main()
