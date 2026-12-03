---
name: ark-game-proto
description: |
  機率規格書 → 可玩 H5 slot 驗證雛型（PixiJS 8）executor（製程 C 段演出驗證）：編 game-config、單檔試玩＋驗證台、與 Go 快測逐局對照；另附正式演出版型 Stage。
  使用此 skill 當提及：機率雛型、slot 雛型、H5 雛型、PixiJS slot、演出驗證機率、規格書做成可玩版本、試玩機率、
  規格缺口、規格書對 Go 引擎、逐局對照、seed 重現、FG 演出、Bonus 演出、驗證台、正式演出版型、Stage、試玩改 PixiJS、GameService、SpinResult、引擎回放試玩。
  不適用於：寫機率規格書（→ ark-game-prob）、Go 快測／三向 verdict（→ ark-game-quicktest）、
  連線協定、Go Server、⑧ 抽離、正式 Client 與素材打包（→ ark-web-game）、一般網頁／dashboard（→ ark-html-dashboard）。
metadata:
  schema_version: "1.2"
  status: active
  author: paddyyang
  category: view
  form: executor
  domain: game
  version: "1.11.0"
  updated: 2026-12-03
  outputs:
    - { format: data, audience: ai }
    - { format: html, audience: human }
  render: html
  depends_on:   # ark-book（拍板書）、ark-html-report（html_images）為 review_build 選配
    - { name: ark-game-prob, version: "^1.4.0" }
    - { name: ark-game-quicktest, version: "^2.0.0" }
    - { name: ark-book, version: "^1.0.0" }
    - { name: ark-html-report, version: "^1.0.0" }
---

# ark-game-proto — 規格書直接編成可玩雛型，同一顆引擎演出給人看、精算給機器驗

> **功能總覽**（原 description 前段，2026-10-29 移入正文）：
> 機率規格書 → 可玩 H5 slot 驗證雛型（PixiJS 8）executor：製程 C 段「演出驗證」，接在 ark-game-prob（prob-spec.md）之後。
> ① proto_build 把 prob-spec.md 經玩法 adapter 編成 game-config.json（參數帶表編號來源、規格缺口 gaps、§2 驗證目標）；
> ② 單檔 index.html：轉輪／連線／FG 或 Bonus 演出＋驗證台（L1 精算、L2 蒙地卡羅、缺口回驗、Go 對照、單局軌跡、seed 重現、情境搜尋）；
> ③ --go-config 規格書 ⇄ Go 快測設定檔逐鍵對照；④ go_parity 以 Go math/rand 與 Go 快測引擎同 seed 逐局對照。
> 內建玩法模型：collect-mult、coin-lock、house-collect、huff-house、frame-chest、fu-collect、fx3-climb。
> 另附「正式演出版型」Stage（scripts/stage）：game.js（數學零修改）→ PixiJS 8 演出＋HUD，結果只經 GameService 取得
> （Local／Http／Ws／Replay），SpinResult JSON Schema、整數金額；引擎回放試玩（⑦-lite）。


一句話：**雛型是「第二個實作者」**——只讀 prob-spec.md 重做一次引擎；算得回 §2 快測數字、和 Go 引擎同 seed 逐局一致，
才代表規格書寫得夠完整；算不回來的地方就是規格缺口（gaps），雛型把它標出來、推定、回驗、附 Go 證據。

> 製程位置：ark-game-prob（C1 prob-spec.md）⇄ ark-game-quicktest（C2 Go 快測）→ **ark-game-proto（C3 演出驗證雛型）**。
> 試點：彌勒佛（xlsx 模式）精算總 RTP 99.85% vs 規格 99.94%、Go 逐局 4,020 萬手 0 差異；Tiger and Dragon（qt 模式）約 96.3%（Bonus 抽樣估計）vs 96.49%、2,030 萬手 0 差異。

## 前置需求

| 依賴 | 誰需要 | 缺了會怎樣 |
|------|--------|-----------|
| ark-game-prob 1.4+（其 ps_mdview）| proto_build 讀 md | 找不到即退出；設 `ARK_GAME_PROB_SCRIPTS` 或從 repo 根目錄執行 |
| prob-spec.md 含附錄 ```strip 帶面 | proto_build | 舊格式會明確報錯：先用 ark-game-prob `ps_run` 重產（人工區保留）|
| node 18+ | tests、go_parity | 只影響測試與逐局對照 |
| go 1.20+ + 該款 Go 快測引擎 | go_parity | 只影響逐局對照 |
| 瀏覽器 | index.html | PixiJS 走 jsDelivr，失敗退 `vendor/pixi.min.js`；`--inline-pixi` 產離線單檔 |

## 資產地圖（先讀這張表再動工）

| 路徑 | 用途 | 何時載入 |
|------|------|---------|
| `scripts/proto_build.py` | md → `game-config.json` → `index.html`；`--go-config` 逐鍵對照 + 補缺值；`--go-parity` 內嵌逐局對照結果；`--config-only`；`--inline-pixi`；`--strict`（不一致 exit 3）| 平常只跑這支 |
| `scripts/proto_common.py` | 讀 md（ps_mdview）、通用段（盤面 / Pay table / Strip）、§2 驗證目標、表格小工具 | 改通用解析 |
| `scripts/adapters/<adapter>.py` | 玩法語意：`build()` 表格 → config、`GAPS`（推定 + 回驗 + Go 證據）、`targets_extra()`、`go_rules()` / `go_fill()` | 新玩法加一支；見 `references/adapter-guide.md` |
| `scripts/src/slot-core.js` | 數學核心（純函式，瀏覽器 / Worker / node 共用）：RNG 分流、`spin`、`exact`（L1）、`simulate/report`（L2）、`findSeed`；玩法模型 `MODELS[...]` | 改規則或加模型 |
| `scripts/src/go-rand.js` | Go math/rand（rngSource + Intn）逐位元移植 | 逐局對照 |
| `scripts/src/app.js`、`art.js`、`template.html` | 驗證台 + PixiJS 演出層；SVG 佔位美術（名稱 = 規格符號代碼，`cfg.art` 選套）| 改演出 / 換美術 |
| `scripts/go_parity.py` + `scripts/goparity/<model>_trace.go` + `scripts/tests/go_parity.js` | 暫存複本注入 trace → go run → JS 同 seed 逐局比 | 規格書或引擎改版後 |
| `scripts/tests/` | `test_proto_build.py`（golden、Go 對照、單檔 html、UI 冒煙）、`core_test.js`（決定性 / 演出不改結果 / 模型一致性 / 精算對 §2）、`ui_smoke.js`（DOM / Pixi / Worker 替身跑完整驗證台與每種玩法演出，無瀏覽器也能驗）、`huff_parity.js`（huff-house ⇄ Go `cmd/sim -trace` 逐局）、`browser_check.js`（系統 Chrome / Edge 無頭＋DevTools 協定，真瀏覽器跑驗證台與每種玩法演出、截圖＋JSON 報告，零 npm 相依）、`cdp.js`（共用瀏覽器驅動：Playwright Page 常用子集，browser_check 與 Stage smoke 共用）| 改腳本後；⑥ 交付前跑 `browser_check` |
| `scripts/review_build.py` | **拍板包**（佈局契約 v3.3）：彙整 ⑦ 試玩單檔 `play.html`、② 素材總覽自足版、⑥⑦ 驗收報告＋代表截圖（WebP）、`review-manifest.json` → `data/slot/<slug>/review/`（≤ 5 MB）；**拍板書**：`review/<slug>-decision/`（ark-book 契約：序＋每個待拍板事項一章＋自動附錄）→ ark-book `book_build` 產生 `index.html`（無 ark-book 時退回 REVIEW.md ＋ 簡易導覽頁）；`--run-checks` 先跑 browser_check ＋ smoke | 送審／demo 前 |
| `references/architecture.md` | 四層架構、三原則、SpinResult / config 契約、驗證三層 | 第一次用或改架構 |
| `references/adapter-guide.md` | 寫 adapter / 加玩法模型 / 加 Go trace 的步驟與檢查表 | 新遊戲 |
| `references/go-parity.md` | 逐局對照原理（RNG 移植、抽值順序、封頂語意）與排錯 | 對照出差異時 |
| `assets/slot-proto-arch.svg` | 架構圖 | 文件 / 簡報 |
| `scripts/stage/` | **Stage 正式演出版型（1.1）**：`runtime/`（core / service / slot / features，載入順序見 `runtime/manifest.json`）、`schema/spin-result.schema.json`、`stage_build.py`（資料夾 / `--single` 單檔 / `--serve`）、`tests/`（stage_test.js、test_stage_build.py、mock_server.js、smoke.js）| 做正式演出、遷移 Proto 試玩、接 Server；先讀 `references/stage-architecture.md` |
| `scripts/engine_trace.py`、`engine_trace_batch.py`、`scripts/stage/replay/game.js` | **引擎回放試玩（⑦-lite，1.6）**：把 slot_math_squad 的 Go 快測引擎複本加鉤子（GameCheck 記盤面、GameProcess 後記贏分、反射關道具卡／BB／保底）跑 N 局 → `proto-stage-trace/1` 軌跡 → 通用回放遊戲包循環播放；批次版依 `data/slot/_catalog/catalog.yaml` 每款挑引擎，20 萬局 RTP 不在 80～110% 不出試玩 | 還沒有規格書／⑥ 的線上遊戲，先要一個「數學 = 快測引擎」的可玩版 |
| `references/stage-architecture.md`、`stage-game-pack.md`、`stage-api.md` | Stage 分層與檔案、遊戲包契約與遷移指南、slot-bot HTTP 契約 | 對應工作 |
| `golden/stage-demo/game.js` | Stage 無版權示範遊戲包（Ways + 鎖格重轉、佔位美術）| Stage 回歸基準 |
| `golden/milefo/`、`golden/tiger-and-dragon/`、`golden/three-pigs/`、`golden/huffnpuff-open-house/` | 各模型的輸入 md、Go 設定檔、parity 記錄、期望 config（huff 另附 rtp-report.json） | 回歸測試基準 |

## 決策樹

```
手上有什麼？
├─ prob-spec.md（1.4+）且玩法已有 adapter（milefo / tiger_dragon / three_pigs / huffnpuff_open_house / magic_lamp）
│   python scripts/proto_build.py --md <prob-spec.md> --adapter <a> --out output/slot-proto/<slug> [--go-config <Go 設定檔>]
│   └─ 開 index.html：L1 全 PASS → 規格書數學完整；有 FAIL → 看「規格缺口」分頁
├─ 新遊戲、玩法近似既有模型 → 照 references/adapter-guide.md 寫 adapters/<slug>.py（只寫表格語意 + GAPS）
├─ 新玩法機制（既有模型裝不下）→ slot-core.js 加 MODELS['<model>']（play / present / statsAdd / groupReport）+ EXACT_FG + goparity/<model>_trace.go
├─ 有 Go 快測引擎 → python scripts/go_parity.py --engine … --go-config … --game-config … --seed 42 --n 200000 --out parity.json
│   └─ 差異 ≠ 0 → references/go-parity.md 排錯（多半是抽值順序或封頂語意）；0 差異 → proto_build --go-parity parity.json 內嵌
└─ 舊 md（無 ```strip）→ 先 ark-game-prob ps_run 重產
```

### Stage（正式演出版型）

```
手上有 Proto 試玩模板的 game.js（或新遊戲照 stage-game-pack.md 寫）
├─ 遷移：複製 game.js → 數學段不動、演出段改 Pixi（features[type].Stage、presentation.stage）
├─ data/slot/<slug>/game/pixi-client/{game.js, stage.yaml} → python scripts/stage/stage_build.py --slug <slug> [--folder | --serve] [--require-assets]
│   （素材版控分層：stage.yaml assets_base 指的內部參考〔L3〕找不到 → 佔位模式照常建置，清冊記 assets_mode；要真圖才驗收時加 --require-assets）
│   → output/slot/<slug>/game/pixi-client/single/index.html（單檔）＋ data/.../stage-build.json 清冊（佈局契約 v3 ⑦；任意路徑用 --game --out）
│   └─ 開 index.html：?seed= 重現、?rng=go 用 Go Float64 流；除錯「強制」分頁 = 搜尋真 seed；「服務」分頁錄製 / 重播軌跡
├─ 驗：node scripts/stage/tests/stage_test.js --game <新> --orig <原>（結果一致 / 契約 / 分層 / Http）；smoke.js 截圖 0 error
├─ 接 Server（HTTP）：node scripts/stage/tests/mock_server.js --game <game.js> → ?service=http&base=…&game=…&dev=1；契約 references/stage-api.md
├─ 引擎回放試玩（⑦-lite）要貼真圖（1.10.0）：stage.yaml `symbol_images: {1: WW.png, 11: M1.png, …}`（顯示碼 → 相對 assets_base 的圖）
│   → stage_build --slug，或 --game replay/game.js --odds trace.json --assets-base <圖夾> --symbol-images <stage.yaml>；缺圖照舊色塊
└─ 接 Server（ark-go WS，1.5.0）：stage.yaml service: {kind: ws}（或 ?service=ws&url=ws://…/ws&ark_id=…&dev=1）；mock：node scripts/stage/tests/mock_ws.js；
   網路、斷線續玩、協定協商、分包發布的規則在 ark-web-game（references/wire-protocol.md、delivery.md）

只有 Go 快測引擎、還沒規格書（⑦-lite 引擎回放）
├─ 單款：python scripts/engine_trace.py --engine <slot_math_squad>/SLOT/<款>/<引擎> --n 2000 --sim 200000 --out data/slot/<slug>/game/replay
│   → stage_build.py --game scripts/stage/replay/game.js --odds data/slot/<slug>/game/replay/trace.json --out output/slot/<slug>/game/replay/single --single
├─ 全部：python scripts/engine_trace_batch.py --catalog data/slot/_catalog/catalog.yaml --msq <slot_math_squad> --repo . --report <json>
└─ 限制：數學 = 引擎（可能是調參版，不等於線上）；特色遊戲只顯示贏分摘要；符號用代碼標籤。正式 ⑦ 仍走規格書 → ⑥ → Stage
```

## 守門

| 規則 | 條件 | 嚴重度 |
|------|------|--------|
| L1 精算 | RTP 類 \|精算−§2\| ≤ 容許（§2 容許誤差，預設 0.2 pp）；平均類相對 ≤ 1–5% | 驗證台紅 / 綠 |
| L2 模擬 | \|模擬−精算\| ≤ 95% CI | 驗證台 |
| 規格缺口 | 每條 gap 必有 推定 + 回驗方式；有 Go 證據標「Go 已證」| 交付必列 |
| Go 設定檔對照 | `--strict` 下 mismatch > 0 | exit 3 |
| 逐局對照 | mismatch > 0 | exit 1 |
| 演出不改結果 | 同 seed present / 非 present 結果必一致（core_test）| 測試失敗 |

| Stage 結果一致 | LocalService 與 Proto Logic 同 seed 10 萬局 total 倍數差 ≠ 0 | stage_test 失敗 |
| Stage 契約 | SpinResult 不過 Schema（含浮點金額、帳不平）| 不播放、不改餘額 |
| Stage 分層 | 演出層呼叫 slotLogic 抽值函式或 Math.random | stage_test 失敗 |
| Stage 單檔 | `--single` 超過 `--budget-mb`（預設 15）| exit 3 |

## 邊界

- **規格書是唯一來源**：Go 設定檔只用來對照、以及補規格書缺的值（標來源 + 記 gap），不覆蓋規格書已有的值。
- **結果先決、演出後演**：`spin()` 一次算完；演出只讀 SpinResult；「強制情境」= 搜尋真實 seed，不存在改結果的後門。
- **數學 RNG 與演出 RNG 分流**：假轉分數、聽牌、出場順序、復活這類演出抽選不吃數學流。
- **抽值順序 = Go 引擎順序**：改順序會破壞逐局對照；新模型照 Go 程式的呼叫順序寫。
- **驗證台不是正式前端**：美術是程式產生的 SVG 佔位圖、無音效、無帳務；不仿任何原廠美術 / 商標。
- **Stage 是正式演出版型，但不含帳務 / session**：餘額只顯示 GameService 回傳值（Http／Ws 模式由 Server 權威；連線方式與帳務歸屬見 ark-web-game）；美術來自遊戲包素材，競品裁圖只供內部參考、不入 skill 與 data。
- **Stage 數學零修改**：遊戲包的 `CFG` 與玩法 logic 與來源逐字相同，演出層零抽值；兩者由 `stage_test.js` 的 parity-src 與 layering 兩項檢查把關。
- **不做 Go 快測**：L2 約 1M 手/秒，千萬手級驗收仍走 ark-game-quicktest。

## 版本

| 版本 | 日期 | 內容 |
|---|---|---|
| 1.11.0 | 2026-12-03 | 兩個新玩法模型＋兩個通用 hook（aidev 回貢）：① `fu-collect`（福星高照4：5×4 福字收集盤，綠吸紅／金吸全盤、箭頭一般／反比、保底、滿盤 JP、封頂；抽值順序照 Go 福星指路）＋adapter `fu_xing_gao_zhao_4`（§4 M-1～M-3、F-1～F-11、J-1、A-2 逐表讀法，F-8 八張無標題表依序判讀，GAPS 7）＋`goparity/fu-collect_trace.go`；② `fx3-climb`（福星高照3 步步高升：SS 面額 → 砍分閘門 → Super → 貼 GW／YW／+1 → 白金 FW → 吸分 → 分數上限預估，逐行移植 C++ 的 Go 版、int32 語意）＋adapter `fu_xing_gao_zhao_3`（規格書只有骨架 → adapter 自帶 `generic()`，參數取快測設定檔；`proto_build` 優先用 adapter.generic）＋`goparity/fx3-climb_trace.go`（引擎是 package main → 呼叫引擎 -trace 轉格式）；③ 通用 hook：`MODELS[..].hand`（整手由模型自理，給每手流程與通用 spin 不同的引擎）、`mgPost`（每手 MG 停輪後額外抽值；其他模型不受影響）；④ `src/sfmt-rand.js`：SFMT19937 逐位元移植（＝Go portkit，C++ SFMT.c 非 SIMD），`go_parity.js` 標頭 `rng=sfmt` 時改用它並逐手比 SFMT 耗用次數、標頭非數字值保留字串。app.js L1／L2／軌跡／情境／兩款 FG 場景、art.js 原創美術套 `fu_xing_gao_zhao_4`／`fu_xing_gao_zhao_3`。測試：`test_sfmt_rand_matches_go_portkit`（不依賴資料）；兩款本體測試同神燈慣例——線上機率不進 golden，在含 `data/slot/fu-xing-gao-zhao-{3,4}` 的 repo 內才跑。aidev 實測：Go 逐局對照各 200 萬手 0 不一致（含 SFMT 耗用） |
| 1.10.0 | 2026-11-06 | 引擎回放試玩（⑦-lite）可貼符號圖：stage.yaml `symbol_images`（或 `--symbol-images`）→ `stage_build` 與 odds 同段注入 `globalThis.REPLAY_ASSETS`（素材清單掃描也看得到）→ `replay/game.js` 掛 `sym_S<顯示碼>`，盤面沒出現的碼不收、缺圖照舊色塊；只有圖沒有 odds 時單檔註解不再崩；`stage_build` VERSION 補齊（原停在 1.8.0）；測試 `test_replay_symbol_images`。試點歡樂聖誕（ho-ho-ho）13 張 |
| 1.9.0 | 2026-11-05 | .ark 工具中立佈局雙讀（ark-agent-os ≥ 2.2）：`proto_common` 找 ark-game-prob 先 `.ark/skills` 再 `.kiro/skills`；`stage_build` 認 `.ark` 或 `.kiro` 的 aidev 根；`engine_trace_batch` 產生的 stage.yaml／README 指令依本 skill 實際所在技能目錄 |
| 1.8.0 | 2026-10-27 | 素材版控分層（Paddy 拍板，雛形要能從 git 一次重產）：`stage_build --slug` 找不到 `assets_base`（內部參考 L3，例：D 槽競品裁圖）→ 佔位模式照常建置（runtime 本來就以佔位圖演出），清冊 `stage-build.json` 加 `assets_mode`（ref／partial／placeholder），`assets_base` 只寫 repo 相對路徑或 `external:<最後兩層>`／`placeholder`，不再寫各機器絕對路徑（避免換機器就改到進 git 的清冊）；`--require-assets` 缺圖就擋；佔位模式且 stage.yaml 有 `bundles:` 時不產 manifest／release.json（原本必要 bundle 為空會讓 wg_release 擋下整個建置——豬來 ⑦ 在沒有 D 槽的機器建不起來的真正原因），清冊記 `release_note`；測試 `test_slug_placeholder_mode_and_require_assets` |
| 1.7.0 | 2026-10-23 | review_build 還原局與正式 Client（十階段 S-4 試行，神燈寶藏）：`--no-play`（R-3：不收 ⑦ 單檔、不連 ⑥ 驗證台、不收 ⑥⑦ 驗收截圖，兩者內嵌線上機率等級參數）、`--exclude-link <glob>`（例 prob/prob-spec*、docs/reports/*live*）、`--client-checks <e2e 資料夾>`（⑧-C 正式 Client e2e 報告合併為 checks/client-e2e.json＋截圖 WebP）、`--play-url`（測試環境試玩網址） |
| 1.6.2 | 2026-10-22 | engine_trace：`--config`（QT_CONFIG 傳給引擎＝線上機率 config）、`--keep`（保底／天井為線上基本規則時不被 __trialTune 關掉）、`LoadProbSetting*`、多回傳值取贏分、`go:debug randseednop=0`；smoke 點擊逾時 60 s。W1 26 款 ⑦ 一律改用線上 config 重產 |
| 1.6.1 | 2026-10-22 | description 縮到 894 字元（prompt_lint PL-020，原 1,157 > 1,024）：連線、Go Server、⑧ 抽離、正式 Client 觸發詞移交 ark-web-game；內容不變 |
| 1.6.0 | 2026-10-22 | **引擎回放試玩（⑦-lite）**：`engine_trace.py`（Go 引擎複本注入鉤子：所有 `GameCheck*` 記主遊戲盤面、`GameProcess` 後記贏分＋反射讀押注／特色欄位、`__trialTune` 關道具卡／Buy Bonus／保底，引擎崩則改原設定重跑並標記；押注欄位缺時讀 main.go 常數；go.mod 版本高於本機自動降版；下載不到的產圖模組換 stub；全 0 欄位裁掉）→ `proto-stage-trace/1`；`engine_trace_batch.py`（依總目錄挑引擎、RTP 80～110% 守門）；`stage/replay/game.js` 通用回放遊戲包；ReplayService `loop`；首批 18 款上線遊戲可玩 |
| 1.5.0 | 2026-10-22 | 連線版（ark-web-game 計畫 P2）：`service/wire.js`（ark-go wire 編解碼，與 Go 黃金封包 `tests/fixtures/wire-golden.json` 逐字相同）、`service/arkconn.js`（auth、sn、推播、alive、逾時、自動重連；`ready()` 不另開連線避免同帳號互踢）、`WsService`（分段組回、缺段 fetch、426 協定協商、重試同 requestId、Schema 驗證）；Http／Ws 加 `ack`、`fetch`，init 帶 `protocol`；`Proto.playPending`（init 帶 pending → 先播再開放 SPIN）；module 演完 ack；啟動指標 `app.metrics.time_to_playable_ms`；`stage_build --bundles`（manifest.json＋經 ark-web-game `wg_release` 產 release.json）、`--service`／stage.yaml `service:`；`smoke.js --check-metrics`；mock `tests/mock_ws.js`；stage_test 新增 wire／arkconn／ws／pending。試點 huffnpuff 經 WS 連 game-server：端到端 9/9、WsService ⇄ LocalService 1 萬局 0 不一致 |
| 1.4.1 | 2026-10-22 | `stage_build` 掃素材清單（node 載入 game.js）時也先注入 `odds` → 「沒有 odds 就丟錯」的遊戲包建得起來（試點：神燈寶藏 ⑦ 以 ⑥ `proto/game-config.json` 當 odds，數學唯一來源 = 規格書；⑦ ⇄ ⑥ 同亂數流逐局 220 萬手 0 不一致）；`test_odds_required_game_loads_with_odds` |
| 1.4.0 | 2026-10-22 | 新玩法模型 `frame-chest`（神燈寶藏）：SC 落點掛框 → FG 同格再出 SC 升級（銅→銀→金，金框再中給額外獎）→ 結算逐格開木／銀／金箱 → 金箱 ≥4 抽表 F-8 特殊事件；L1 依「觸發盤條件分布」（權重 × 組觸發率選組，組內拒絕抽樣）跑整場 FG；adapter `magic_lamp`（讀 xlsx 原樣表 F-1～F-8、§1 規格簡述原文、§4 參數備註「表 M-1 線上權重」R-8 裁定；§2 空 → targets_extra 讀 rtp-report ＋ 同次 ChanceReport）；`goparity/frame-chest_trace.go`（全域 math/rand：Seed 自檢、引擎 stdout 導 DevNull）Go 逐局 2,200 萬手 0 不一致；slot-core 新增 `mg.all_board`（Go 停輪前空抽一次，對齊 RNG 流）；app.js L1／L2／缺口自動回驗（fc_spins、fc_event）／單局軌跡／FG 開箱演出／情境；美術套 `magic_lamp`；core_test frame-chest 一致性檢查；`tests/cdp.js` Linux root 自動加 `--no-sandbox`。線上機率不進 golden：`test_magic_lamp_frame_chest` 在含 `data/slot/magic-lamp` 的 repo 內才跑 |
| 1.3.0 | 2026-10-20 | 佈局契約 v3.5「拍板包不與各階段產出重疊」：`review_build` 新增 `publish_docs`（定版家 md 旁產同名 html＋`content-src` 戳記，冪等、不覆寫他工具的成對 html）、`clean_review`（白名單外舊檔清掉，含 v1.2.4 的 docs/、prob-spec.html、proto.html 複製品）、`linked_items`（成品改 `../<stage>/…` 相對連結，不複製）、清冊多 `links`、來源改相對 repo 路徑、`--export <資料夾>` 產可帶走包（拒寫 data/）、結案報告不進送審包、`broken_links` 斷連結檢查；golden 拍板書 03 章連結改指定版家 |
| 1.2.5 | 2026-10-19 | 佈局契約 v3.4 十階段：`review_build` 階段表改為 ⑨ 送審拍板（拍板書各章拍板欄全部填完才算完成，否則顯示「⏳ 送審中」）＋ ⑩ 上線成效（偵測 ark-game-report `docs/reports/*-d<N>.html／.json`，相容舊 `perf-review`）；導覽頁、拍板書第 1 章與附錄文字「九階段」→「十階段」；golden `review-book/` 同步 |
| 1.2.4 | 2026-10-19 | 拍板包導覽修正（依網頁地圖分析）：外部成品（prob-spec、驗證台、快測報告、交付單、報告）全部複製進 `review/`、md 轉可讀頁（`review/docs/`，頁首「← 回拍板書」），整包可傳可離線；書內成品連結一律開新分頁（書留原分頁），複製進來的 HTML（試玩版除外）加浮動「← 回拍板書」（新分頁 → 關分頁；直接開檔 → 回書）；拍板書新增自動第 1 章「現況：一頁看完」（結論、各章拍板欄狀態、成品、驗收、九階段）；附錄改為網頁地圖＋驗收逐項＋報告；HuffNPuff 改用 ark-book 1.1 `storybook` 風格 |
| 1.2.3 | 2026-10-19 | 拍板書：`review_build` 偵測 `review/<slug>-decision/book.yaml` → 每次重產附錄（成品、驗收、九階段、定版家報告）→ ark-book `book_lint` ＋ `book_build`（style 取 book.yaml，HuffNPuff 用 neon）→ `review/index.html`；人工章節不動、舊 REVIEW.md 併入後移除；導覽頁可列定版家 `docs/reports/`（戳記吻合連 HTML，否則連 md）。golden `review-book/`、test_review_decision_book |
| 1.2.2 | 2026-10-19 | 拍板包 `review_build.py`（契約 v3.3 `review/`）；共用瀏覽器驅動 `tests/cdp.js`；Stage `smoke.js` 改自動選後端（Playwright 或系統 Chrome / Edge）、`--scenes all`、`--query`、逐情境帳務與玩法檢查、exit 1 on FAIL；pytest：`test_review_build.py`、Stage `test_smoke_real_browser`（SLOTPROTO_BROWSER=1）、`test_stage_build` 子程序加 `-X utf8`（Windows cp950）。HuffNPuff ⑦ 試玩版首次真瀏覽器驗收 9/9、stage-demo 資料夾／單檔／HttpService 皆過 |
| 1.2.1 | 2026-10-19 | 新增 `tests/browser_check.js`：不需 Playwright，用系統 Chrome / Edge 無頭模式＋DevTools 協定（Node 22 內建 WebSocket）在真瀏覽器載入驗證台 → 面板檢查、每種玩法各演一場逐段截圖、L2、頁面錯誤蒐集，輸出 `browser-check.json`＋截圖；exit 2 = 環境不足。四款 golden 驗證台全過；pytest `SLOTPROTO_BROWSER=1` 才跑 |
| 1.2.0 | 2026-10-19 | 新玩法模型 `huff-house`（Huff N' Puff Open House）：四建材各擲觸發率（先中先得）＋ ≥6 顆 Open House；House Spin（K-019 漸進封頂）／Open House（四房鑰匙晉級、升級加框、+1 手、宮殿重玩遞減、強盤面池）。模型可設 `C.fdraw` 讓 spin 改用 Float64 抽值（Go `pickW`／`floorIdx` 同語意）→ 可對 Go `math/rand` 逐局對照；L1 觸發率改四維顆數卷積解析。adapter `huffnpuff_open_house`（讀 prob-spec §4 huff 參數表，`go_rules` 40 鍵一致）＋ 美術套；`tests/huff_parity.js` 40 萬局 0 不一致；新增 `tests/ui_smoke.js`。修正：`merge()` 陣列／計數表欄位相加變字串（L2 多 Worker 合併；也影響 house-collect 強度統計）、`generic()` 盤面「3×5（附註）」解析失敗、`proto_build` 傳 `doc["md_path"]` 讓 adapter 不依賴 CWD 找報表；Ways 支援 `board.wild_from_reel` |
| 1.1.2 | 2026-10-19 | stage_build 支援機率設定檔：`stage.yaml` 的 `odds:`（或 `--odds`）→ 在 game.js 前注入 `globalThis.HUFF_ODDS`（單檔內嵌／資料夾 odds.js；壞 JSON 擋下；清冊記 odds sha16）；stage-game-pack 補遊戲包 odds 模式寫法。試點 HuffNPuff 交付物 index.html 與 Go 引擎同 seed 2 萬局 0 不一致 |
| 1.1.1 | 2026-10-16 | 修正 `?rng=go` 數學流：Go `Float64()` 是 `float64(Int63())/2^63`（1.1.0 誤用低 53 位元，與真 Go 不同流）；gorand 測試改用 Go 實跑黃金值；stage-api 補 Go Server 雛型 |
| 1.1.0 | 2026-10-16 | 新增 Stage 正式演出版型（`scripts/stage/`）：PixiJS 8 演出 + Pixi HUD、GameService（Local / Http / Replay / Recorder）、SpinResult Schema `proto-stage-result/1`、`stage_build.py --slug`（佈局契約 v3 ⑦ `game/pixi-client`）、mock slot-bot server、go-rand Float64 數學流；golden `stage-demo`；試點 Huff N' Puff Open House |
| 1.0.0 | 2026-10-15 | 驗證雛型 skill 化：proto_build、collect-mult / coin-lock、go_parity 逐局對照 |
