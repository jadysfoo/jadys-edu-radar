# Jadys Edu Radar · 開源教育雷達

**Discover. Learn. Grow.** · 發現全球優質開源教育資源

[English](README.md) · [简体中文](README.zh-CN.md) · [繁體中文](README.zh-TW.md)

![MIT](https://img.shields.io/badge/license-MIT-blue) ![Stars](https://img.shields.io/github/stars/jadysfoo/jadys-edu-radar) [![Tests](https://github.com/jadysfoo/jadys-edu-radar/actions/workflows/tests.yml/badge.svg)](https://github.com/jadysfoo/jadys-edu-radar/actions/workflows/tests.yml) ![Agent Skills](https://img.shields.io/badge/Agent_Skills-edu--radar-teal) [![Daily updates](https://github.com/jadysfoo/jadys-edu-radar/actions/workflows/daily-scan.yml/badge.svg)](https://github.com/jadysfoo/jadys-edu-radar/actions/workflows/daily-scan.yml)

<!--snapshot-->已收錄 87 項有效資源 · 最近更新 2026-12-29T08:47:06Z<!--/snapshot-->

家長、教師和 AI Agent 可以查詢適合 3–18 歲學習者的資源，覆蓋學前、小學、初中和高中。GitHub 倉庫儲存公共目錄，**edu-radar** 技能負責自然語言搜尋、資源分析、個性化推薦、私人收藏、訂閱及學習計劃。瀏覽已有資源無需 Token、伺服器或付費 AI API。

## 在 Muse 中使用

將下面這段文字複製到私人 Muse 對話中。[完整安裝說明](integrations/muse/INSTALL.zh-TW.md)包含離線用法、核驗步驟和平臺能力差異。

```text
請在我的私人 Muse 空間安裝並初始化 Jadys Edu Radar。讀取 https://github.com/jadysfoo/jadys-edu-radar 中的 skills/edu-radar/SKILL.md，再讀取 data/manifest.json。告訴我真實的資料更新時間和資源數。按當前賬號能力建立可搜尋的教育資源中心，展示今日推薦、最新發現、教育階段、學科、收藏及訂閱。空間功能不可用時，用分割槽訊息和連結。保留私人偏好，每日提醒先徵得我的授權並核驗任務。優先讀取中央資料庫，不執行第三方教育倉庫程式碼。
```

可以問「找適合 6 歲兒童的自然拼讀資源」「找小學一年級 10 以內加減法，不要 20 以內的」「找初中物理互動實驗」「用這兩項資源安排 14 天學習」。搜尋會檢查明確要求的年齡、課程體系、知識點、語言、資源型別和使用門檻。缺少證據時顯示未知。

## 收錄範圍和更新

20 個學科覆蓋英語、語文、數學、科學、物理、化學、生物、歷史、地理、程式設計、人工智慧、美術、音樂、邏輯、其他語言、生活教育、體育、綜合課程、教師資源和無障礙教育。形式包括音訊、教學影片、繪本、PDF、練習冊、題庫、遊戲、模擬實驗、課程、AI 技能及教學工具。可檢視[全部 25 種形式](config/resource_types.json)和[教育體系](config/education_systems.json)。

從[資料入口](data/manifest.json)讀取統計、推薦與最新掃描報告。GitHub Actions 每天 UTC 02:00（北京時間 10:00）執行增量掃描，每週日 UTC 04:30 深度檢查。GitHub 可能延遲排程。候選佇列分批處理，首批目標為 300 項，實際數量見本頁頂部。安裝一次 Skill 後即可讀取後續資料版本。

## 評分、安全和版權

GitHub 搜尋結果、倉庫描述、Topics、README、目錄、Release、主頁、許可證及社群資料構成證據。100 分由教育價值 25 分、階段匹配 20 分、可用性 20 分、完整性 15 分、許可權 10 分、維護 5 分及社群認可 5 分組成。低星資源也可入選，靜態教材可獲得完整維護分。規則評分與命中依據儲存在每條記錄中。[評分方法](docs/methodology.md)

程式碼、教學內容、媒體、外鏈分別記錄使用許可權。許可權未知時請先向原作者核實。自動檢查有盲區，家長可先預覽原始資源。收藏、訂閱、學習偏好及進度儲存在私人空間或本機。[隱私說明](PRIVACY.md) · [安全報告](SECURITY.md)

## 本地開發和維護

使用 Python 3.11 或更新版本，在虛擬環境中執行：

```sh
python -m pip install -r requirements.txt
python -m pytest -q
python -m scanner.main validate
python skills/edu-radar/scripts/search.py "可列印數學練習題" --local data
python -m scanner.main daily --queries 2 --candidates 10
```

維護者可從 Actions 手動執行 Daily scan 或 Weekly validation。工作流使用內建 GITHUB_TOKEN，完成測試和資料校驗後提交更新。使用者端的搜尋指令碼只使用 Python 標準庫。[架構](docs/architecture.md) · [資料介面](docs/data-api.md) · [維護方法](docs/maintenance.md)

透過[Issue 表單](https://github.com/jadysfoo/jadys-edu-radar/issues/new/choose)推薦資源、舉報失效連結、分類錯誤、版權或隱私問題。請附公開證據，省略兒童個人資訊。[貢獻指南](CONTRIBUTING.md)

專案程式碼使用 [MIT 許可證](LICENSE)。Jadys Edu Radar 是獨立開源專案，與 GitHub、Muse、OpenAI 及其他教育機構不存在官方關聯。
