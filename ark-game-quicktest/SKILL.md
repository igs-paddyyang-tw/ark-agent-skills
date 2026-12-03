---
name: ark-game-quicktest
description: |
  Go 快測膠合層（製程 C2 段）：config-spec → odds.json 骨架 → lint → 跑 Go 快測 → rtp-report 與三向 verdict（只回報數值不下結論）；2.4 起另收魚機快測（fishsim 契約 × 打法模型 → gate／打法敏感度／命中率對理論）；機率規格書已移至 ark-game-prob。
  使用此 skill 當使用者或 agent 提及：快測、RTP 模擬、Monte Carlo、odds.json、輪帶權重、觸發率驗證、三向守門、
  spec_lint 第二向、快測報告、report_1.0.0.txt、config-spec 轉快測設定、跑 Go 快測、RTP 誤差、體感區間、
  魚機快測、fishsim、開火模擬、打法敏感度、打法漏洞、魚種命中率對理論、掉珠率驗證。
  不適用於：機率規格書與 prob-spec（→ ark-game-prob）、設計機率架構與 K 卡取捨（→ ark-game-prob）、
  改 game_process.go 的玩法邏輯（人／工程師）、決議 Open Questions（→ ark-grill-me）、
  產 config-spec（→ ark-game-spec gs_dev）。
metadata:
  schema_version: "1.2"
  status: active
  author: paddyyang
  category: process
  form: executor
  domain: game
  version: "2.6.1"
  updated: 2026-12-03
  outputs:
    - { format: data, audience: ai }
    - { format: md, audience: ai }
  render: none
  depends_on:
    - { name: ark-game-spec, version: "^2.0.0" }
    - { name: ark-game-prob, version: "^1.0.0" }
    - { name: ark-md-report, version: "^1.0.0" }
---

# ark-game-quicktest — 規格 ↔ 快測範本 ↔ 驗證報告

> **功能總覽**（原 description 前段，2026-10-29 移入正文）：
> C2 段「Go 快測」的膠合層：以機率工程師的 Go 快測範本（data/references/prob-workflow/quicktest-template）為 runtime，
> deterministic 做三件事——① qt_config：config-spec.yaml（P-002，value 一律 null）+ gdd-pack 符號賠率 + decisions → 範本契約的
> odds_<ver>.json 骨架（結構定案、機率參數留 null，非 null 欄位必附來源）；② qt_lint：有 null 不准跑、無來源不准填、符號/輪帶/權重自洽；
> ③ qt_run / qt_report：實例化範本、patch 常數、go run、把 report_<ver>.txt 解析成 rtp-report.json 並編成 ark-md-report（type: data），
> verdict 走 P-003 三向（RTP ±容許、觸發率對照 P-005 體感區間、config-spec 無效值阻斷）。只回報數值不下結論。
> v2.0：機率規格書（prob-spec / 參數表 / 隱性規則）職責已移至 ark-game-prob，`--probspec` 轉呼叫同層 ark-game-prob。


一句話：**範本是引擎，本 skill 保證兩頭對得回規格**——進去的 config 每個非 null 值都有決議來源，出來的報告每個數字都原樣可追，
中間的玩法邏輯（`game_process.go`）由人改。RTP 是模擬結果不是輸入（P-002 / P-003）。

## 前置需求

| 依賴 | 誰需要 | 缺了會怎樣 |
|------|--------|-----------|
| `pyyaml` | 全部 | exit 8 |
| 快測範本目錄（`--template`，預設 `data/references/prob-workflow/quicktest-template`） | qt_run | exit 2 |
| Go ≥ 1.20（`go` 在 PATH，或 `--go` / `$GO_BIN`） | qt_run 實跑 | exit 8，engine/ 已實例化可拿去別台跑 |
| ark-md-report（同層） | qt_report 的 report_lint / register | 略過 lint（結果標 PASS 但未驗） |

## 資產地圖

| 路徑 | 用途 | 何時載入 |
|------|------|---------|
| `scripts/qt_config.py` | config-spec + gdd symbols + decisions → `odds/odds_<ver>.json` + `qt-config.yaml`（結構、符號表、provenance）；v1.2 另寫 `structure.pay_mode / lines / bet_cost`（gdd「對獎方式 / 收費」或 `--pay-mode --lines --bet-cost`）。**符號分類（ISSUE-QT-001）**：只有線賠符號（group==normal 或無 group 但有 odds）進 `extra_odds.odds`；WILD/trigger/collectible/jackpot 不進 odds 表、改記 `symbols[].role`，不被當線賠要值 | 規格決議完、要開快測 |
| `scripts/qt_lint.py` | QT-NULL / QT-PROV / QT-SYM / QT-REEL / QT-RANGE；v1.2 加 **QT-ENGINE**（結構超出範本 3×3 線型 5 線收費 5 → error，`engine.customized: true` 降警告）/ **QT-CAP**（sym_id ≥ 32、主遊戲組合 > 11、FG 型 > 4 → error）/ QT-SYMID（警告）→ `lint-report.json`；error exit 3 | 任何人手填 odds.json 後必跑 |
| `scripts/qt_run.py` | lint → 複製範本到 `engine/` → patch main.go（含 v1.2 的 odds 載入路徑跟版本、固定 seed `--seed`）/ game_process.go 常數 → `go run .` → qt_report | 跑快測 |
| `scripts/qt_report.py` | `report_<ver>.txt` → `rtp-report.json` → md-report（三向 verdict）；v1.2 加 `template_caveats`（偵測範本已知偏差 F-1/F-2/F-5/F-6/F-7，md「範本已知偏差」節）；`--publish docs/reports/data` | 已有報告檔、只要驗證 |
| `scripts/qt_verify.py`（2.6.1）| **自有快測引擎（還原件）**：`quicktest.yaml` 宣告 `qt_route: existing-report` 時不跑範本，只驗已正規化的 `qt-report/rtp-report.json`（QV-ROUTE／QV-SCHEMA／QV-GATE 以 qt_report 同一套三向重算／QV-SAMPLE／QV-STALE）；rejected exit 3、inconclusive exit 0 | 還原件 ④、後台樣板 viz 站 |
| `references/quicktest-contract.md` | quicktest.yaml（目標）/ odds.json 語意 / rtp-report.json / 三向規則 | 建目標檔、改 lint 時 |
| `scripts/tests/` | golden：範本 `report_1.0.0.txt` 解析與三向、範本 odds 通過 lint、null/provenance 阻斷、決議填值；`test_qt_fish_run.py` 用假 fishsim（`fixtures/fish/fake_fishsim.py`）測魚機 gate／findings／區間／路徑 | 改腳本後 |
| `references/quicktest-targets.template.yaml` | quicktest.yaml 範本：單版 target_rtp／rtp_tolerance／feel，多版 `versions[]`（qt_report `--version-id`） | 新遊戲要建目標檔時複製改 |
| `scripts/port/`（2.2.0 路線 C）| C++ 快測 → Go 移植與 Go 世代 live 重跑：`cpp/cpp_trace.py`（g++ -m32 編原 C++、固定 seed、逐局追蹤）、`go/portkit`（SFMT19937 與 C++ 逐位元相同、MSVC rand、平行執行、Go 快測報表格式）、`cpp_parity.py`（同 seed 逐局對照）、`gen_config.py`（config-map → config json＋逐鍵來源標記 live／xlsx／engine／ruled／filled:*）；SOP `references/cpp-port-sop.md` | 舊遊戲（C++／Go 世代）重跑快測、還原線上機率 |
| `scripts/fish/qt_fish_run.py`（2.4.0）| 魚機快測：qt-config.yaml → 平行跑專案的 fishsim（打法 × 種子）→ `rtp-report.json`＋md（ark-md-report data 型，report_lint）＋html；gate、打法敏感度、命中率／附加獎勵率 vs 理論 95% 區間；**2.5.0 起理論門檻支援權重魚（倍率調和平均）、命中後抽總倍率（表加權平均），旋風／閃光等動態門檻魚移到 `per_fish_dynamic` 不比對**；**2.6.0 契約 v2：runs 可帶任意 fishsim 旗標（清單展開組合）、頂層 `flags`、每列 `config` 別名（不進 gate），`per_fish` 選填 → 多人桌可接**；exit 0／3／2 | 魚機 ④⑤ 快測 |
| `references/fish-quicktest-contract.md`（2.4.0）| 魚機 qt-config 欄位、fishsim 旗標與輸出 JSON 契約、理論值公式、Findings 規則 | 新魚機接快測、寫 fishsim 時 |
| `references/restore-stages-sop.md`（2.2.1）| 還原局每款流程 ⓪→④→③⑤→⑥-lite→⑦ 與 W1 26 款累積規律（找對版本、目標 RTP 取法、砍分五型、保底／天井、引擎坑）；gen_config 多層輪帶、expr 可用 symbol_map | 舊遊戲批次還原到單機試玩 |

## 決策樹

```
拿到一款遊戲的規格
├─ 還沒決議（game-spec.draft）→ 先 ark-grill-me → gs_decide → gs_dev（config-spec.yaml）
├─ python scripts/qt_config.py --out data/quicktest/<slug> --config-spec <run>/dev-spec/config-spec.yaml --gdd data/gdd/<slug> --decisions <decisions.yaml>
│     └─ 看 qt-config.yaml.notes：盤面未定 / 符號無 sym_id / 賠率缺 → 回規格補，不手填
├─ 輪帶、權重、門檻 → 機率工程師依 K 卡設計後填進 odds.json，每個值在 qt-config.yaml.provenance 記決議 D-id
├─ python scripts/qt_lint.py --dir data/quicktest/<slug>
│     ├─ QT-NULL → 還有未定參數，回決議；QT-PROV → 有值沒來源，補 D-id 或改回 null
│     ├─ QT-ENGINE → 盤面 / 對獎 / 線數 / 收費 / Wild·Scatter ID 超出範本；工程師改 engine/ 後在 qt-config.yaml 加 `engine: {customized: true, note: …}`
│     ├─ QT-CAP → 範本 Recorder 陣列會越界 panic；sym_id 改到 ≤ 30 或請工程師擴陣列
│     └─ PASS → 可跑
├─ 玩法不是範本的 3×3 線型 → 工程師改 engine/game/game_process.go（P-004 K 卡→Go 映射），本工具不碰邏輯
├─ python scripts/qt_run.py --dir data/quicktest/<slug> --rounds 10000000 --targets quicktest.yaml --config-spec <config-spec.yaml>
│     ├─ 沒 go → engine/ 已就位，拿去 daemon 主機（~/.local/go）跑，再 qt_report --report engine/report_<ver>.txt
│     └─ qt-report/<date>-quicktest-<slug>.md：verdict confirmed / inconclusive / rejected
├─ rejected → 看 Findings（P0 RTP 偏離 / null 偷渡；P1 體感區間）→ 調參重跑；confirmed → 審核後彙整
├─ 路線 B（範本不支援的玩法；十階段定版 C-6）：不客製範本，直接用 ⑧ Go Server 的機率模組模擬（同一份程式，Server 與快測不分岔）
│     ├─ cd data/slot/<slug>/game/go-server && go run ./cmd/sim -n 20000000 -seed <seed> -workers 8 -json <報告.json>
│     ├─ 轉範本報告格式：python data/slot/<slug>/quicktest/_tuning/sim_to_qt_report.py → qt-report/report_<ver>.txt → qt_report 三向 verdict
│     ├─ 機率模組改動後回歸：go run ./cmd/sim … -check quicktest/qt-report/sim-kb-final.json（或 rtp-report.json），逐欄相同才算沒改壞
│     └─ 首例 huffnpuff-open-house（機率模組 internal/prob/huff；Server 範本與抽離 SOP 見 ark-web-game）
├─ 路線 C（2.2.0；舊遊戲重跑）：C++ 快測 → Go 移植（逐局 0 不一致）或 Go 世代引擎改讀 json → 線上機率經 config-map 產生 config（每鍵標來源）→ 2,000 萬局 → qt_report
│     ├─ python scripts/port/cpp_parity.py --cpp-src <C++ 專案> --engine data/slot/<slug>/quicktest/engine --config …/cpp-original.json --n 1000000 --out …/port/parity.json
│     ├─ python scripts/port/gen_config.py --map …/_tuning/config-map.yaml --root data/slot/<slug> --engine …/cpp-original.json --out …/config/live.json
│     └─ 上線款不改線上值；對不上 → 敏感度分析＋G-xx 待裁定（範例：cash-mania、forest-bash、cakebonanza；SOP references/cpp-port-sop.md）
├─ 魚機（2.4.0）：不走範本，見下方「魚機快測」節（`scripts/fish/qt_fish_run.py`）
└─ 要機率規格書 / 參數表 / 隱性規則 → 用 **ark-game-prob**（`ps_run.py --qt data/quicktest/<slug>`）；本 skill 的 `qt_run --probspec` 會轉呼叫同層 ark-game-prob（未給 `--prob-out` 時落點交 ps_run 依 `ARK_GAME_ROOT` 決定）
```

## 魚機快測（2.4.0）

魚機沒有「一手」，最小單位是一發，結果還受打法影響 → 快測＝**開火模擬 × 打法模型**。技能不帶模擬器：
每款魚機在 go-server 寫 `cmd/fishsim`，照 `references/fish-quicktest-contract.md` 吐 JSON 即可接。

```bash
# 在專案根目錄（路徑以 --root 為基準，預設 cwd）
python scripts/fish/qt_fish_run.py --qt-config data/fish/<slug>/quicktest/qt-config.yaml --shots 1000000   # 煙霧
python scripts/fish/qt_fish_run.py --qt-config data/fish/<slug>/quicktest/qt-config.yaml                   # 照 runs 全跑
python scripts/fish/qt_fish_run.py --qt-config … --out-dir output/fish/<slug>/qt-check                       # 不覆蓋定版報告
```

- qt-config：`tool`（fishsim 的 Go 套件目錄或執行檔）、`config`、`bet`、`per_frame`、`runs[{aim, seeds, shots}]`、`gate{total, tolerance}`；選配 `slug`／`title`／`out_dir`／`runs_dir`／`bonus_key`（預設 bead）／`aim_deviation`（預設 0.01）／`fields`（設定檔欄位名覆寫）
- 判準：gate＝random × 3 種子、20M 發（一般廳 50M），三個都在目標 ± 容許內；**必跑最偏打法**（richest／cheapest／最佳比值），偏離 > 1% 標 P2、總 RTP > 1 標 P1；命中率＝game_rate ÷ 倍率、附加獎勵率＝drop_ppm ÷ 1e6，二項 95% 區間外格數 > run 數 ÷ 4 標 P2
- 產物：`rtp-report.json`（設定檔與 qt-config sha16）＋`<date>-quicktest-<slug>.md`＋`.html`；原始 JSON 落 `output/fish/<slug>/qt-runs/`
- 首例：貓魚傳說（`data/fish/cat-fish/quicktest/`）；收編驗收 gate.totals 與專案版逐字相同（0.958037／0.957704／0.959714）

## 目錄

```text
data/quicktest/<slug>/
├── quicktest.yaml        目標：target_rtp / rtp_tolerance / feel[{game, preset|band}] / game / slug
├── qt-config.yaml        structure{reels, rows, symbols[code, sym_id, odds], wild_id, scatter_id} / provenance{欄位: D-id|來源} / notes
├── odds/odds_<ver>.json  範本契約（main/free reel_data、extra_odds{odds, gates, weights…}）
├── lint-report.json
├── engine/               範本實例（勿手改 odds；玩法改 game/game_process.go）
│   └── report_<ver>.txt、AwardRangeData_<ver>.csv、ReelSetData_<ver>.csv
└── qt-report/            rtp-report.json、<date>-quicktest-<slug>.md
```

## 三向守門（P-003）

| 向 | 規則 | 結果 |
|----|------|------|
| ① RTP | \|Total RTP − target_rtp\| ≤ rtp_tolerance（預設 0.005） | FAIL → P0 |
| ② 體感 | 各特殊遊戲 1/Freq 落在 P-005 區間（preset：驚喜型/期待型/節奏型/核心體驗型/稀有大事件/標準節奏/高頻小獎，或自訂 band） | FAIL → P1 |
| ③ 無效值 | config-spec parameters 有 value 且無 decision；`mode: restore-live`（ark-game-spec 還原模式）改判每鍵 value 為 `$ref` 且可解析到設定檔 | FAIL → P0 |

verdict：任一 FAIL → rejected；全 PASS → confirmed；有 SKIP（缺目標）→ inconclusive。信心：樣本 ≥ 1e7 high / ≥ 1e6 medium / 其餘 low。

## 邊界

- **不決定數值**：qt_config 只搬結構與有決議的值；輪帶、權重、門檻由機率工程師填，沒來源的值 lint 擋。
- **不改玩法**：範本 `game_process.go` 是 3×3 線型；新機制靠人改。patch 只動 engine 副本的常數（軸數、列數、Wild / Scatter ID、回合數、版本、odds 載入路徑、seed），`data/references` 範本本身不改。
- **範本已知偏差**：見 `docs/reports/review/2026-10-01-quicktest-template-review.md`（F-1～F-11）與設計文件 `docs/designs/2026-10-01-quicktest-template-design.md`；qt_lint 擋會讓結果錯或 panic 的（F-3、F-4），qt_report 對只影響解讀的加註（F-1、F-2、F-5、F-6、F-7）。
- **可重現**：`--seed` 固定時，同設定 + 同 CPU 數結果相同（worker 數 = NumCPU）；`--seed 0` 回到範本的時間 seed。
- **報告只回報**：verdict 是守門結果，不是設計結論；Volatility / Percentiles 定義待 math-reviewer（Stage 1a Accumulator 日後當外掛接上）。
- **Jackpot / 道具卡**：範本未啟用，報告段為「尚無資料」，解析保留原樣。
- **機率規格書已移出**：prob-spec / 參數表 / xlsx / 隱性規則等機率規格書產出職責在 v2.0 移至 **ark-game-prob**（`ps_run.py`）；本 skill 只產快測與 rtp-report，`qt_run --probspec` 轉呼叫同層 ark-game-prob。
