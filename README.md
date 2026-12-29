# ark-agent-skills 目錄

> 單一真相來源：`igs-paddyyang-tw/ark-agent-skills`。
> 各專案以 `sync_default_skills.py` 或逐 skill 複製取用。

**目錄章節由 `scripts/gen_readme.py` 依各 `SKILL.md` 的 frontmatter 產生。**
新增／移除 skill 後執行一次，不要手改表格 —— 手動維護的索引必定過期。

**統計：61 active + 0 stubs = 61 skill 目錄｜稽核：P0=0 P1=0 P2=30 P3=0（2026-09-22）**

> ⚠️ 這行是**手寫的**，而 `gen_readme --check` 只驗下方產生的目錄段、**抓不到它漂掉**
> （2026-09-11 就發現它停在「60 active + 0 stubs」，實際是 59 + 4）。
> 數字一律以守門輸出為準。

## 守門（四道，改東西前後都跑）

```bash
python ark-skills-align/scripts/audit_skills.py --repo .   # metadata 稽核（P0–P3 要全 0）
python scripts/gen_readme.py --check                       # README 目錄段與 frontmatter 一致
python -m pytest scripts/tests/ -q                         # 🔴 CLI 契約：每支 --help 必須 rc=0 且無副作用
python -m pytest ark-wiki-engine/scripts/tests/ -q         # wiki 引擎（68 條）
python -m pytest ark-agent-bot-builder/scripts/tests/ -q   # scaffolder 產出契約（16 條）
```

> 🔴 **前兩道驗的是 metadata 與目錄結構，不驗「程式跑不跑得起來」。**
> 2026-09-11 實測 74 支 CLI：16 支 `--help` 回非 0、**6 支 rc=0 卻在當下目錄建檔案**
> （`scaffold_project.py --help` 會產出整個專案骨架到 `./--help/`），
> 另有 16 支因缺第三方依賴連用法都印不出來。全部已修，並加上第三道守門釘住。
>
> 分析報告見 `kiro-cli/docs/reports/2026-09-11-ark-agent-skills-repo-analysis.md`。

---

<!-- BEGIN GENERATED CATALOGUE -->

> **53 個 Skill**，三軸分類：職能（`category`，分節）× 形態（`form`：⚙️ 執行＝跑自帶腳本／📝 指示＝照 SKILL.md 做）× 領域（`domain`）。
> 本節由 `scripts/gen_readme.py` 依各 `SKILL.md` 的 frontmatter 產生，**不要手動編輯**。

## ① 流程鏈 Process

> 輸出：MD 給 AI｜`category: process`｜12 個

| Skill | 形態 | 領域 | 定位 |
|-------|------|------|------|
| `ark-agent-role-profile` | 📝 指示 | 通用 | 以三檔位訪談（quick / standard / deep）引出 agent 的角色定位，產出結構化 `role-profile.yaml`（identity / stance / scope / … |
| `ark-agent-team-design` | 📝 指示 | 通用 | 從業務目標設計 agent team 的編制：三檔位訪談（quick 套用編制樣板 / standard 6 題 / deep 交 ark-grill-me 拷問），產出 `team-spec.yam… |
| `ark-code-spec-validator` | 📝 指示 | 通用 | 驗證 code 與 spec/design 文件的一致性，產出 Drift Report。 |
| `ark-game-judge` | ⚙️ 執行 | 🎮 遊戲 | 遊戲畫面評審團 executor：三位 AI 評審（資淺玩家、資深玩家、美術顧問）各自看同一套遊戲畫面圖打分數、講問題； 程式數「幾個人主動講到」、檢查引文，查證後整理成修正計畫與一頁 HTML 報告… |
| `ark-game-quicktest` | ⚙️ 執行 | 🎮 遊戲 | Go 快測膠合層（製程 C2 段）：config-spec → odds.json 骨架 → lint → 跑 Go 快測 → rtp-report 與三向 verdict（只回報數值不下結論）；2.… |
| `ark-grill-me` | 📝 指示 | 通用 | 在實作前拷問設計：AI 逐一提問決策樹的每個分支，直到人類與 AI 達成共識。 |
| `ark-mcp-builder` | 📝 指示 | 通用 | 建立高品質 MCP（Model Context Protocol）Server 的指南， 讓 LLM 能透過設計良好的 Tools 與外部服務互動。 |
| `ark-prompt-spec-validator` | ⚙️ 執行 | 通用 | 驗證 Markdown 提詞與 AI 內文（SKILL.md、agent system prompt、steering 文件、 給 AI 看的 wiki/報告內文）是否符合 ark-agent-ski… |
| `ark-quality-gates` | ⚙️ 執行 | 通用 | 一支指令跑三道品質關並產出報告：tests（pytest＋覆蓋率）、lint（語法檢查＋ruff）、 security（內建規則：硬編碼密鑰、eval／exec、shell=True、SQL 字串拼接… |
| `ark-skill-creator` | 📝 指示 | 通用 | 建立新 Skill、修改和改善既有 Skill、測量 Skill 效能。 |
| `ark-spec-executor` | ⚙️ 執行 | 通用 | 讀取 ark-superpowers 產出的 plan.md（7 欄任務表 + AC-ID + 依賴），以 deterministic 腳本 解析契約 → DAG 排序 → 逐任務派給 runner … |
| `ark-superpowers` | 📝 指示 | 通用 | 產出工程標準化文件（Spec 規格、Design 設計/ADR、Execution Plan 執行計畫）， 基於 power-engineer-skills 框架，協助資深工程師與技術領導者 將技術決… |

## ② 平台生成器 Scaffolders

> 輸出：專案骨架｜`category: scaffolder`｜6 個

| Skill | 形態 | 領域 | 定位 |
|-------|------|------|------|
| `ark-agent-bot-builder` | 📝 指示 | 通用 | 產出 ark_bot_agent 套件消費端的 Bot workspace 骨架 —— 裝 wheel + 產設定檔， 不手搭架構（runtime / Web UI / 記憶 / TG polling… |
| `ark-agent-init` | 📝 指示 | 通用 | 產出完整的 agent workspace 配置（steering、agents、prompts、skills、settings、 knowledge、memory），根據使用者指定的角色自動生成。 |
| `ark-agent-team-builder` | 📝 指示 | 通用 | 產出 ark_team_agent 套件消費端的多 agent 團隊 daemon 骨架 —— 裝 wheel + 產設定檔， 不手搭架構（team daemon / 多 runtime / Kanb… |
| `ark-docker-deploy` | 📝 指示 | 通用 | 產出容器化部署配置（Dockerfile + docker-compose.yaml + .dockerignore + 部署腳本）， 支援 Python / Node / Go 專案自動偵測，mul… |
| `ark-web-game` | ⚙️ 執行 | 🎮 遊戲 | 網頁遊戲 ⑦⑧ 工程：把單機試玩版做成「Server 算結果、網路傳送、PixiJS Client 只演出」—— 結果契約、網路協定與斷線續玩、⑧ 數學抽離成 Go Server、交付與灰度。 |
| `ark-webapp-generator` | 📝 指示 | 通用 | 產出完整的「webbot」應用骨架 —— 一個 lifespan 一次啟動四層： FastAPI Server + Web Chat UI、BaseSkill 插件系統、WorkflowEngine … |

## ③ 管線元件 Pipeline

> 輸出：結構化資料｜`category: pipeline`｜8 個

| Skill | 形態 | 領域 | 定位 |
|-------|------|------|------|
| `ark-agent-cli` | ⚙️ 執行 | 通用 | 統一 Agent CLI 閘道（kiro／claude／gemini／codex 同一介面）＋背景 sub-agent（分段執行、checkpoint 續跑、預設唯讀、空轉熔斷、用量統計、終態回報），… |
| `ark-browser-tool` | ⚙️ 執行 | 通用 | 獨立的網頁操作與測試工具（executor 型，捆綁 Playwright 腳本，不需要任何 LLM／API key）。 |
| `ark-community-cli` | ⚙️ 執行 | 🎮 遊戲 | 社群訊息蒐集與分析的 CLI skill：以標準 SOP 從 Discord（自家伺服器，bot 唯讀）與 X／Twitter（日本市場， X API v2 pay-per-use）取得訊息，統一 s… |
| `ark-db-query` | ⚙️ 執行 | 通用 | Agent 直接呼叫的多資料庫查詢工具箱（executor 型，捆綁可執行 scripts/，非產碼食譜）。 |
| `ark-pipeline-recipes` | 📝 指示 | 通用 | 資料管線與 LLM 工具的產碼食譜集：照食譜在專案裡寫出標準模組（圖表、ETL 轉換與匯出、 KPI 計算、異常偵測與告警、LLM 成本追蹤、翻譯、LLM 摘要／分析／意圖解析、管線資料契約）。 |
| `ark-telegram-sender` | ⚙️ 執行 | 通用 | 通用 Telegram 發送 Skill：文字訊息（HTML 格式）、檔案附件、圖片。 |
| `ark-web-scraper` | 📝 指示 | 通用 | 產出進階網頁爬蟲 Skill，基於 Scrapling 框架。 |
| `ark-wiki-engine` | ⚙️ 執行 | 通用 | Agent 直接呼叫的 Wiki 知識庫 executor（捆綁可執行 scripts/，不掛 MCP、不跑 server）。 |

## ④ 呈現層 View

> 輸出：HTML / 視覺（給人看）｜`category: view`｜7 個

| Skill | 形態 | 領域 | 定位 |
|-------|------|------|------|
| `ark-frontend-design` | 📝 指示 | 通用 | 產出獨特、生產級品質的前端介面，具備高設計水準；並可先產出完整設計系統 （色彩、字型、元件、間距規範 + CSS 變數）再據此開發，確保一致性。 |
| `ark-game-art` | ⚙️ 執行 | 🎮 遊戲 | Ark web game 點陣美術產圖 executor：**給素材、產新圖**。 |
| `ark-game-proto` | ⚙️ 執行 | 🎮 遊戲 | 機率規格書 → 可玩 H5 slot 驗證雛型（PixiJS 8）executor（製程 C 段演出驗證）：編 game-config、單檔試玩＋驗證台、與 Go 快測逐局對照；另附正式演出版型 St… |
| `ark-html-dashboard` | 📝 指示 | 通用 | 產出 Self-contained 互動式 HTML 數據儀錶板，使用 Chart.js 圖表、 KPI 卡片、篩選器、排序表格，所有資料內嵌於單一 HTML 檔案。 |
| `ark-html-report` | 📝 指示 | 通用 | 產出專業的單檔 HTML 報告（技術報告、日報/週報、數據分析、競品分析、專案總結、N-M-P-Q 報告）。 |
| `ark-pixel-animation` | ⚙️ 執行 | 🎮 遊戲 | 產出復古遊戲像素動畫 executor（單檔 HTML，Canvas 2D 或 PixiJS）：低解析邏輯畫布、固定色盤、整數倍放大、8–12 FPS 點陣節奏， 角色待機／集氣／施法／收招等循環動作… |
| `ark-svg-animation` | ⚙️ 執行 | 🎮 遊戲 | 原創遊戲向量美術產生器（executor，零相依 ESM，瀏覽器與 node 共用）：① 生物逐格動畫 —— 依「體型＋物種名」產生游動、被捕動畫 （SVG 字串陣列＋meta：viewBox、錨點、… |

## ⑤ 文件輸出 Document

> 輸出：MD / Office｜`category: document`｜13 個

| Skill | 形態 | 領域 | 定位 |
|-------|------|------|------|
| `ark-book` | 📝 指示 | 通用 | 教學產出：把主題寫成「一本書」，雙軌輸出（Markdown 章節給 AI ingest、單檔 HTML 書給人讀），內建教學引擎與守門腳本，登錄到圖書館目錄。 |
| `ark-daily-news` | 📝 指示 | 通用 | 產出科技日報：MD-first 雙軌流程。 |
| `ark-docx-tool` | 📝 指示 | 通用 | 當使用者想要建立、讀取、編輯或操作 Word 文件（.docx 檔案）時使用此技能。 |
| `ark-game-prob` | ⚙️ 執行 | 🎮 遊戲 | 機率規格書（prob-spec）executor（製程 C 段）：機率表 xlsx 或快測結果 → prob-spec.md（每個數字可回溯來源）＋ HTML／Excel 報告與守門；與 ark-ga… |
| `ark-game-report` | ⚙️ 執行 | 🎮 遊戲 | Slot 新機上線成效報告 executor（D+7／D+14／D+30）：取數 → 能力盤點 → 指標與歷史分位 → 洞察草稿 → 單檔 HTML，另含十階段結案報告；只算數字與草擬，結論由人確認。 |
| `ark-game-spec` | ⚙️ 執行 | 🎮 遊戲 | 遊戲規格書 executor（製程 A+B 段）：競品影片分析 → 機制分析 → 規格草稿與決議 → dev-ready spec／config-spec → GDD 素材總覽與交付夾；入口 gs_r… |
| `ark-marketing` | 📝 指示 | 🎮 遊戲 | 遊戲行銷與成長策略：ASO（應用商店優化）、CRO（轉換率優化）、 文案撰寫、社群行銷、UA（用戶獲取）、LiveOps 活動規劃。 |
| `ark-md-report` | 📝 指示 | 通用 | 產出「給 AI 看」的結構化分析報告 Markdown（Content 軌），與 ark-html-report（View 軌）成對。 |
| `ark-pdf-tool` | 📝 指示 | 通用 | 處理 PDF 檔案的所有操作。 |
| `ark-pptx-tool` | 📝 指示 | 通用 | 任何涉及 .pptx 檔案的情境皆使用此技能——無論作為輸入、輸出或兩者皆是。 |
| `ark-release-notes` | 📝 指示 | 通用 | 當使用者需要從 git log 產出結構化 changelog 或版本說明時使用此技能。 |
| `ark-retention-analysis` | 📝 指示 | 🎮 遊戲 | 玩家留存與 LTV 分析：Cohort 分析、留存曲線、LTV 預測、流失預警。 |
| `ark-xlsx-tool` | 📝 指示 | 通用 | 當試算表檔案為主要輸入或輸出時，請使用此技能。 |

## ⑥ 維運 Ops

> 輸出：診斷 / 驗證｜`category: ops`｜7 個

| Skill | 形態 | 領域 | 定位 |
|-------|------|------|------|
| `ark-env-doctor` | ⚙️ 執行 | 通用 | 當使用者遇到開發環境問題時使用此技能。 |
| `ark-github-cli` | ⚙️ 執行 | 通用 | git／GitHub 統一閘道：讀（同步平台文件到 knowledge/github/、程式碼與 issue／PR 搜尋）＋寫（開發收尾：memory 瘦身、索引同步、具名 commit／push，有… |
| `ark-grafana-query` | ⚙️ 執行 | 通用 | Grafana 監控查詢工具箱（executor 型），agent 用 bash 直接呼叫 scripts/ 下的腳本。 |
| `ark-mobile-adb` | ⚙️ 執行 | 🎮 遊戲 | Android／BlueStacks 裝置操作（Python CLI 直接包 adb）＋遊戲 AI QA（aiqa：測試清單生成、執行、報告、按鍵精靈式 macro、playtest 試玩報告）。 |
| `ark-pixi-release` | ⚙️ 執行 | 通用 | PixiJS 跨平台 Release Gate（Web＋iOS＋Android，Capacitor 9）：判斷專案能不能出版，任何必要檢查失敗就停，不產生「成功」結論。 |
| `ark-skills-sync` | ⚙️ 執行 | 通用 | ark-agent-skills（https://github.com/igs-paddyyang-tw/ark-agent-skills.git）的 skills 生命週期技能： 專案（消費端）安裝… |
| `ark-weknora-cli` | ⚙️ 執行 | 通用 | WeKnora 企業 RAG 知識庫的 CLI 閘道：智能體／知識庫問答（含 citation）、業務口徑路由與 SQL 決策（永不執行 BigQuery，交 ark-db-query）、知識寫入與更… |

## 🗑️ 已移除（保留供遷移）

> 兩種形態：目錄只剩 `README.md`，或保留 `SKILL.md` 但 frontmatter 標 `status: deprecated`（讓舊觸發詞仍導向遷移說明）。**不計入上方總數。**

| Skill | 遷移到 |
|-------|--------|
| `ark-anomaly-detector` | 已併入 ark-pipeline-recipes（讀 references/anomaly-detector.md） |
| `ark-chart-generator` | 已併入 ark-pipeline-recipes（讀 references/chart-generator.md） |
| `ark-code-review` | 已併入 ark-quality-gates（lint 關（ruff＋語法），可直接執行；原產碼食譜在 references/recipes/code-review.md） |
| `ark-cost-tracker` | 已併入 ark-pipeline-recipes（讀 references/cost-tracker.md） |
| `ark-dashboard-health` | 已併入 ark-env-doctor（端點模式 `env_doctor.py --endpoints`；原文在 references/dashboard-health.md） |
| `ark-data-contract` | 已併入 ark-pipeline-recipes（讀 references/data-contract.md） |
| `ark-doc-coauthoring` | 已併入 ark-superpowers（「工作模式 → coauthor（互動共筆）」；原文在 references/modes/coauthor.md） |
| `ark-etl-pipeline` | 已併入 ark-pipeline-recipes（讀 references/etl-pipeline.md） |
| `ark-kpi-calculator` | 已併入 ark-pipeline-recipes（讀 references/kpi-calculator.md） |
| `ark-llm-tools` | 已併入 ark-pipeline-recipes（讀 references/llm-tools.md） |
| `ark-planning-with-files` | 已併入 ark-superpowers（「工作模式 → files（長任務持久化）」；原文在 references/modes/files.md） |
| `ark-project-planning` | 已併入 ark-superpowers（「工作模式 → plan（流程與派工）」；原文在 references/modes/plan-workflow.md） |
| `ark-security-audit` | 已併入 ark-quality-gates（security 關（內建規則＋bandit／pip-audit），可直接執行；原產碼食譜在 references/recipes/security-audit.md） |
| `ark-skills-align` | 已併入 ark-skills-sync（skills 生命週期：專案安裝／更新／健檢、回貢上游、稽核、整併、發列車） |
| `ark-test-runner` | 已併入 ark-quality-gates（tests 關（pytest＋覆蓋率），可直接執行；原產碼食譜在 references/recipes/test-runner.md） |
| `ark-translator` | 已併入 ark-pipeline-recipes（讀 references/translator.md） |
| `ark-uml-generator` | 已併入 ark-superpowers（設計階段「設計圖（Mermaid）」；原文在 references/uml-diagrams.md） |

<!-- END GENERATED CATALOGUE -->

---

## 分類規格（schema 1.2：三軸）

> 權威：`ark-skills-align/references/taxonomy.md`（詞彙與判準）、`references/metadata-schema.md`（欄位）；
> 為什麼拆三軸見 `docs/specs/2026-10-20-skill-taxonomy-three-axis-spec.md`。

每個 `SKILL.md` 的 frontmatter 需有：

```yaml
metadata:
  schema_version: "1.2"
  status: active
  author: paddyyang
  category: pipeline        # 產出什麼（職能）—— 決定 README 分節
  form: executor            # agent 怎麼用：executor｜instruction
  domain: general           # 屬於哪個業務：general｜game
  outputs:
    - { format: data, audience: ai }
  depends_on: []
```

| category | 章節 | 產物性質 |
|----------|------|---------|
| `process` | ① 流程鏈 | 工作流程本身，產出 MD 給 AI 接手 |
| `scaffolder` | ② 平台生成器 | 專案骨架 |
| `pipeline` | ③ 管線元件 | 可被程式呼叫的元件，產出結構化資料 |
| `view` | ④ 呈現層 View | HTML／視覺，**給人看** |
| `document` | ⑤ 文件輸出 | MD／Office 檔案 |
| `ops` | ⑥ 維運 | 診斷、驗證 |

| form | 判準（只看「主要產出誰做的」） |
|------|------|
| `executor` | 自帶 `scripts/` 決定性產生，agent 以 bash 呼叫 |
| `instruction` | LLM 依 SKILL.md 產生；附帶的腳本只做守門／渲染／輔助 |

> `executor`、`domain` **不再是 category**（1.1 把形態、領域塞進職能欄位，違反「判準是產出物而非手段」）——
> 舊複本寫這兩個值 `audit_skills.py` 報 P2 `category-axis-mixed`；`presentation-content` 舊值報 P3。

**新增 category 必須同時登記到 `scripts/gen_readme.py` 的 `SECTIONS`**，
否則該 skill 會落到「⚠️ 未分類」一節。
