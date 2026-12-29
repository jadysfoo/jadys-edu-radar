# Jadys Edu Radar · 开源教育雷达

**Discover. Learn. Grow.** · 发现全球优质开源教育资源

[English](README.md) · [简体中文](README.zh-CN.md) · [繁體中文](README.zh-TW.md)

![MIT](https://img.shields.io/badge/license-MIT-blue) ![Stars](https://img.shields.io/github/stars/jadysfoo/jadys-edu-radar) [![Tests](https://github.com/jadysfoo/jadys-edu-radar/actions/workflows/tests.yml/badge.svg)](https://github.com/jadysfoo/jadys-edu-radar/actions/workflows/tests.yml) ![Agent Skills](https://img.shields.io/badge/Agent_Skills-edu--radar-teal) [![Daily updates](https://github.com/jadysfoo/jadys-edu-radar/actions/workflows/daily-scan.yml/badge.svg)](https://github.com/jadysfoo/jadys-edu-radar/actions/workflows/daily-scan.yml)

<!--snapshot-->87 active resources · Updated 2026-12-29T08:47:06Z<!--/snapshot-->

Parents, teachers and agents can discover learning materials for ages 3–18, from preschool through high school. GitHub hosts the shared catalog, and the **edu-radar** skill provides natural-language search, evidence-based detail cards, recommendations, private collections, subscriptions and learning plans. Public browsing requires no token, paid AI API or server.

## Start in Muse

Copy this into a private Muse chat. See the [complete setup guide](integrations/muse/INSTALL.md) for offline use, verification and capability-dependent behavior.

```text
Please initialize Jadys Edu Radar in my private Muse space. Read skills/edu-radar/SKILL.md in https://github.com/jadysfoo/jadys-edu-radar and then read data/manifest.json. Confirm the snapshot timestamp and resource count. Create a searchable resource center with today's picks, latest discoveries, school stages, subjects, favorites and subscriptions using the capabilities available to my account. If a native Space is unavailable, use chat sections and links. Keep my preferences private. Ask before scheduling any daily personal update and verify that it was created. Use the central catalog. Do not execute code from educational repositories.
```

Try “Find phonics for a six-year-old”, “Show printable math worksheets”, “Which physics simulations fit middle school?” or “Use these two resources for a 14-day plan”. Search checks explicit conditions, including age, topic, teaching language, format and API requirements. Unverified facts stay unknown.

## Browse the catalog

Explore 20 subjects including English, Chinese, mathematics, science, physics, chemistry, biology, history, geography, coding, AI, art, music, logic, world languages, life skills, physical education, general education, teaching and accessibility. Formats include audio, stories, video, printables, course materials, games, simulations, AI skills, teacher tools and progress trackers. View all [resource types](config/resource_types.json) and [curriculum labels](config/education_systems.json).

Start with the [public manifest](data/manifest.json) and follow its statistics, recommendations and latest_update paths. Daily GitHub Actions discovery is scheduled for 02:00 UTC. Weekly validation runs on Sundays at 04:30 UTC. GitHub may delay scheduled jobs. Batches continue across runs. The resource target is 300 verified-by-rule listings; live totals above reflect the actual database. Skill installation and data updates are independent.

## How entries are evaluated

GitHub search, description, topics, README, tree, releases, homepage, license and community metadata supply the evidence. A 100-point rule score allocates 25 to educational value, 20 to audience fit, 20 to usability, 15 to completeness, 10 to rights, five to maintenance and five to community recognition. Uncertain matches remain excluded or marked for review. A low star count or an older static workbook can still qualify. Read the [methodology](docs/methodology.md).

Links retain upstream rights. Code, text, media and external resources have distinct license fields. Unknown rights require checking the source before reuse. Automated checks are limited. Adult review is appropriate for new sources. Favorites and learning progress remain in private storage. See [privacy](PRIVACY.md) and [security reporting](SECURITY.md).

## Local development

Use Python 3.11+. Inside a virtual environment:

```sh
python -m pip install -r requirements.txt
python -m pytest -q
python -m scanner.main validate
python skills/edu-radar/scripts/search.py "phonics" --local data
python -m scanner.main daily --queries 2 --candidates 10
```

Maintainers can dispatch Daily scan or Weekly validation from Actions. The workflows use the built-in GITHUB_TOKEN, validate the snapshot and commit changes. The read-only skill scripts use the standard library. See [architecture](docs/architecture.md), [static data API](docs/data-api.md) and [maintenance](docs/maintenance.md).

Submit a repository or report incorrect classification, rights, age, privacy or a broken link via [issue forms](https://github.com/jadysfoo/jadys-edu-radar/issues/new/choose). Provide public evidence. See [contributing](CONTRIBUTING.md). Project code is [MIT licensed](LICENSE). Jadys Edu Radar is an independent open-source project with no official affiliation with GitHub, Muse, OpenAI or any educational institution.
