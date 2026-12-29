"""Deterministic rules only. Upstream text is data and is never evaluated."""
import re
from datetime import datetime
from pathlib import PurePosixPath
from urllib.parse import urlsplit

from .common import config, matches, public_url


def classify(catalog, text):
    found = {}
    for key, aliases in config(catalog).items():
        if isinstance(aliases, dict):
            aliases = aliases["aliases"]
        hit = next((a for a in aliases if matches(text, a)), None)
        if hit:
            found[key] = hit
    return found


def assess_risk(text):
    rules = config("safety_rules")
    for group, status in (("blocked", "blocked"), ("excluded", "blocked"),
                          ("suspicious", "suspicious"), ("guidance", "parent_guidance")):
        hits = [p for p in rules[group] if matches(text, p)]
        if hits:
            return status, hits
    return "no_known_risk", []


def licenses(repo, body):
    code = (repo.get("license") or {}).get("spdx_id")
    result = dict(code=code if code and code != "NOASSERTION" else "unknown",
                  content="unknown", media="unknown", external_resources="unknown")
    pattern = r"\b(CC0(?:-1\.0)?|CC[ -]BY(?:[ -](?:NC|ND|SA)){0,2}(?:[ -][1-4]\.0)?)\b"
    for key, scope in (("content", r"content|textbook|course materials"), ("media", r"images|illustrations|audio|videos")):
        hit = re.search(r"\b(?:" + scope + r")\s+(?:(?:is|are)\s+)?(?:licensed|released|available)\s+under\s+(?:the\s+)?" + pattern, body, re.I)
        if hit:
            result[key] = hit[1].upper().replace(" ", "-")
    return result


def analyze(repo, body, files, release, timestamp, discovered=None):
    if str(repo["id"]) in config("review_holds"):
        return None, "curation_hold"
    summary = repo.get("description") or ""
    headline = " ".join([repo["name"].replace("-", " "), summary, *repo.get("topics", [])])
    # Topical rules prefer the overview. Safety rules inspect all downloaded text.
    overview = headline + "\n" + body[:3500]
    status, warnings = assess_risk(headline + "\n" + body + "\n" + "\n".join(files))
    if status in ("blocked", "suspicious") or repo.get("fork") or repo.get("archived") or repo.get("disabled"):
        return None, status if warnings else "inactive_or_fork"
    # Links, markup, build instructions and badges commonly mention implementation
    # languages or translation choices, without describing a learning objective.
    curricular = re.split(r"(?im)^#{1,3}\s*(?:tech(?:nology)? stack|installation|build|development|contributing|requirements|setup)\b", overview)[0]
    curricular = re.sub(r"https?://\S+|<[^>]+>|!\[[^\]]*\]\([^)]*\)", " ", curricular)
    subjects = classify("subjects", curricular)
    topics = classify("topics", curricular)
    computing = bool(re.search(r"coding|programming|computer science|learn (?:python|javascript|html|css)|编程|編程|程序设计|程式設計|scratch|blockly",curricular,re.I))
    if not computing:
        for key in ("Python","JavaScript","HTML","CSS"):
            topics.pop(key,None)
    contextual = {"english":r"phonics|literacy|spell(?:ing)?|sight words|english.{0,20}(?:game|learn|lesson|reading|vocabulary|practice|language teaching)|(?:learn|teach|practis|study|kids).{0,18}english|英语|英語|\bESL\b",
                  "physics":r"physics (?:education|lesson|experiment|simulation|for|lab|class)|learn physics|物理|\boptics\b",
                  "history":r"world history|history (?:lesson|education|for kids|class|curriculum)|中国历史|世界历史|歷史|历史",
                  "languages":r"language learning|foreign language|language education|language lessons|外语|外語|其他语言"}
    for field,pattern in contextual.items():
        if field in subjects and not re.search(pattern,curricular,re.I):
            subjects.pop(field)
    for topic, evidence in topics.items():
        subjects.setdefault(config("topics")[topic]["subject"], evidence)
    stages = classify("stages", overview)
    grades = classify("grades", overview)
    systems = classify("education_systems", overview)
    age = re.search(r"(?:ages?|aged)\s*(\d{1,2})\s*(?:to|[-–])\s*(\d{1,2})\b|(?<!\d)(\d{1,2})\s*[-至到–]\s*(\d{1,2})\s*[岁歲]", overview, re.I)
    low, high = (None, None)
    if age:
        a, b = map(int, age.groups()[:2] if age[1] else age.groups()[2:])
        if 0 <= a <= b <= 100:
            low, high = a, b
    else:
        age = re.search(r"(?<!\d)(\d{1,2})[- ]year[- ]old\b|(?:aged|age)\s+(\d{1,2})\b|(?<!\d)(\d{1,2})\s*[岁歲]儿童", overview, re.I)
        if age:
            low = high = int(next(v for v in age.groups() if v is not None))
    if low is not None and (high < 3 or low > 18):
        return None, "outside_age_range"
    audience = next((a for a in config("settings")["audience"] if matches(overview, a)), None)
    if not (audience or grades or stages or low is not None):
        return None, "no_school_age_evidence"
    education = next((x for x in config("settings")["education"] if matches(overview, x)), None)
    types = classify("resource_types", overview)
    extensions = {PurePosixPath(f).suffix.lower() for f in files}
    if ".pdf" in extensions:
        types.setdefault("pdf", "repository contains .pdf")
    if not subjects and education and types:
        subjects["general_education"] = education
    if not (subjects and (education or topics or types) and body.strip() and files):
        return None, "insufficient_learning_evidence"
    actual_files = [f for f in files if not f.startswith(".") and PurePosixPath(f).stem.lower() not in
                    {"readme", "license", "licence", "contributing", "code_of_conduct", "changelog"}]
    home = public_url(repo.get("homepage"))
    demo_match = re.search(r"\[(?:live demo|online demo|play online|try it online|在线体验|在线使用)\]\((https://[^)\s]+)\)", body, re.I)
    demo = public_url(demo_match[1]) if demo_match else None
    external = []
    for url in re.findall(r"\]\((https://[^)\s]+)\)", body):
        if public_url(url) and urlsplit(url).hostname in config("settings")["link_hosts"] and url not in external:
            external.append(url)
        if len(external) == 12:
            break
    if not (actual_files or demo or external):
        return None, "no_material"
    rights = licenses(repo, body)
    safety_status = status if len(body.strip()) >= 180 else "unverified"
    usage = dict.fromkeys(("direct_use", "printable", "online_demo", "local_install", "api_required",
                           "paid_api_required", "account_required", "developer_only", "parent_guidance"))
    for key, clues in {"printable":["printable", "可打印"], "local_install":["local installation required"],
                       "account_required":["requires an account"], "developer_only":["for developers only"]}.items():
        if any(matches(overview, clue) for clue in clues):
            usage[key] = True
    if demo:
        usage.update(direct_use=True, online_demo=True)
    if re.search(r"no api (?:key )?required|无需\s*api|不需要\s*api", overview, re.I):
        usage.update(api_required=False, paid_api_required=False)
    elif re.search(r"requires? (?:an? )?api key", overview, re.I):
        usage["api_required"] = True
    if re.search(r"requires? (?:a )?paid api", overview, re.I):
        usage.update(api_required=True, paid_api_required=True)
    if safety_status == "parent_guidance":
        usage["parent_guidance"] = True
    stars = repo["stargazers_count"]
    days = (datetime.fromisoformat(timestamp) - datetime.fromisoformat(repo["pushed_at"])).days
    static = bool(set(types) & {"pdf","books","textbooks","worksheets","lesson_plans","storybooks"})
    points = dict(education=15 + 5*bool(topics) + 5*bool(education),
                  audience=10 + 5*bool(stages or grades) + 5*(low is not None or bool(grades)),
                  usability=5*bool(actual_files) + 5*bool(types) + 5*bool(home or external or demo) + 5*bool(demo or usage["printable"]),
                  completeness=5*bool(summary) + 5*(len(body) >= 500) + 5*(len(actual_files) >= 3),
                  rights=5*(rights["code"] != "unknown") + 5*(rights["content"] != "unknown"),
                  maintenance=5 if static or days <= 365 else 2, community=min(5, stars.bit_length()))
    weights = config("scoring_rules")
    points = {k: round(v * weights[k] / maximum) for (k,v),maximum in zip(points.items(), (25,20,20,15,10,5,5))}
    score = sum(points.values())
    if score < 60 or safety_status == "unverified":
        return None, "needs_review"
    evidence = [{"field":field,"value":k,"matched":v} for field, values in
                (("subjects",subjects),("topics",topics),("education_stages",stages),("grades",grades),("education_systems",systems))
                for k,v in values.items()]
    if low is not None:
        evidence.append({"field":"age","value":f"{low}-{high}","matched":age[0]})
    if audience:
        evidence.append({"field":"audience","value":audience,"matched":audience})
    return dict(id=str(repo["id"]),schema_version="1.0",name=repo["name"],full_name=repo["full_name"],
                description={"original":summary},github_url=repo["html_url"],homepage_url=home,demo_url=demo,
                owner=repo["owner"]["login"],subjects=list(subjects),topics=list(topics),
                education_stages=list(stages) or ["unknown"],grades=list(grades) or ["unknown"],age_min=low,age_max=high,
                education_systems=list(systems) or ["Unknown"],resource_types=list(types),
                content_languages=list(classify("languages",overview)),
                programming_languages=[repo["language"]] if repo.get("language") else [],
                learning_objectives=[],knowledge_points=list(topics),prerequisites=[],difficulty="unknown",usage=usage,
                licenses=rights,github_stats=dict(stars=stars,forks=repo["forks_count"],open_issues=repo["open_issues_count"]),
                quality=dict(score=score,confidence="medium" if stages or grades else "low",reasons=points),
                safety=dict(status=safety_status,warnings=warnings),classification_evidence=evidence,
                external_resources=[dict(url=url,source=repo["html_url"] + "#readme",rights="unknown") for url in external],
                latest_release=release,created_at=repo["created_at"],updated_at=repo["updated_at"],
                discovered_at=discovered or timestamp,last_checked_at=timestamp,status="active",tags=repo.get("topics",[])), "accepted"
