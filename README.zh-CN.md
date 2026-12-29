# Jadys Edu Radar · 开源教育雷达

**Discover. Learn. Grow.** · 发现全球优质开源教育资源

[English](README.md) · [简体中文](README.zh-CN.md) · [繁體中文](README.zh-TW.md)

![MIT](https://img.shields.io/badge/license-MIT-blue) ![Stars](https://img.shields.io/github/stars/jadysfoo/jadys-edu-radar) [![Tests](https://github.com/jadysfoo/jadys-edu-radar/actions/workflows/tests.yml/badge.svg)](https://github.com/jadysfoo/jadys-edu-radar/actions/workflows/tests.yml) ![Agent Skills](https://img.shields.io/badge/Agent_Skills-edu--radar-teal) [![Daily updates](https://github.com/jadysfoo/jadys-edu-radar/actions/workflows/daily-scan.yml/badge.svg)](https://github.com/jadysfoo/jadys-edu-radar/actions/workflows/daily-scan.yml)

<!--snapshot-->已收录 87 项有效资源 · 最近更新 2026-12-29T08:47:06Z<!--/snapshot-->

家长、教师和 AI Agent 可以查找适合 3–18 岁学习者的资源，覆盖学前、小学、初中和高中。GitHub 仓库保存公共目录，**edu-radar** 技能负责自然语言搜索、资源分析、个性化推荐、私人收藏、订阅及学习计划。浏览已有资源无需 Token、服务器或付费 AI API。

## 在 Muse 中使用

将下面这段文字复制到私人 Muse 对话中。[完整安装说明](integrations/muse/INSTALL.zh-CN.md)包含离线用法、核验步骤和平台能力差异。

```text
请在我的私人 Muse 空间安装并初始化 Jadys Edu Radar。读取 https://github.com/jadysfoo/jadys-edu-radar 中的 skills/edu-radar/SKILL.md，再读取 data/manifest.json。告诉我真实的数据更新时间和资源数。按当前账号能力创建可搜索的教育资源中心，展示今日推荐、最新发现、教育阶段、学科、收藏及订阅。空间功能不可用时，用分区消息和链接。保留私人偏好，每日提醒先征得我的授权并核验任务。优先读取中央数据库，不执行第三方教育仓库代码。
```

可以问「找适合 6 岁儿童的自然拼读资源」「找小学一年级 10 以内加减法，不要 20 以内的」「找初中物理互动实验」「用这两项资源安排 14 天学习」。搜索会检查明确要求的年龄、课程体系、知识点、语言、资源类型和使用门槛。缺少证据时显示未知。

## 收录范围和更新

20 个学科覆盖英语、语文、数学、科学、物理、化学、生物、历史、地理、编程、人工智能、美术、音乐、逻辑、其他语言、生活教育、体育、综合课程、教师资源和无障碍教育。形式包括音频、教学视频、绘本、PDF、练习册、题库、游戏、模拟实验、课程、AI 技能及教学工具。可查看[全部 25 种形式](config/resource_types.json)和[教育体系](config/education_systems.json)。

从[数据入口](data/manifest.json)读取统计、推荐与最新扫描报告。GitHub Actions 每天 UTC 02:00（北京时间 10:00）执行增量扫描，每周日 UTC 04:30 深度检查。GitHub 可能延迟调度。候选队列分批处理，首批目标为 300 项，实际数量见本页顶部。安装一次 Skill 后即可读取后续数据版本。

## 评分、安全和版权

GitHub 搜索结果、仓库描述、Topics、README、目录、Release、主页、许可证及社区数据构成证据。100 分由教育价值 25 分、阶段匹配 20 分、可用性 20 分、完整性 15 分、权限 10 分、维护 5 分及社区认可 5 分组成。低星资源也可入选，静态教材可获得完整维护分。规则评分与命中依据保存在每条记录中。[评分方法](docs/methodology.md)

代码、教学内容、媒体、外链分别记录使用权限。权限未知时请先向原作者核实。自动检查有盲区，家长可先预览原始资源。收藏、订阅、学习偏好及进度保存在私人空间或本机。[隐私说明](PRIVACY.md) · [安全报告](SECURITY.md)

## 本地开发和维护

使用 Python 3.11 或更新版本，在虚拟环境中运行：

```sh
python -m pip install -r requirements.txt
python -m pytest -q
python -m scanner.main validate
python skills/edu-radar/scripts/search.py "可打印数学练习题" --local data
python -m scanner.main daily --queries 2 --candidates 10
```

维护者可从 Actions 手动运行 Daily scan 或 Weekly validation。工作流使用内置 GITHUB_TOKEN，完成测试和数据校验后提交更新。用户端的搜索脚本只使用 Python 标准库。[架构](docs/architecture.md) · [数据接口](docs/data-api.md) · [维护方法](docs/maintenance.md)

通过[Issue 表单](https://github.com/jadysfoo/jadys-edu-radar/issues/new/choose)推荐资源、举报失效链接、分类错误、版权或隐私问题。请附公开证据，省略儿童个人信息。[贡献指南](CONTRIBUTING.md)

项目代码使用 [MIT 许可证](LICENSE)。Jadys Edu Radar 是独立开源项目，与 GitHub、Muse、OpenAI 及其他教育机构不存在官方关联。
