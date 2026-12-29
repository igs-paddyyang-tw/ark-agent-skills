---
name: ark-game-judge
description: |
  遊戲畫面評審團 executor：三位 AI 評審（資淺玩家、資深玩家、美術顧問）各自看同一套遊戲畫面圖打分數、講問題；
  程式數「幾個人主動講到」、檢查引文，查證後整理成修正計畫與一頁 HTML 報告，改完再做新舊盲評。附賓果與 mini-game 兩種遊戲類型的開場範本與範例。
  使用此 skill 當提及：評審團、畫面評審、美術評審、遊戲評分、上市水準評分、遊戲品質評審、前端優化先改什麼、畫面優化、演出節奏、
  請玩家和美術顧問來看、新舊盲評、改版前後比較、修正計畫、賓果房內評審、小遊戲評審。
  不適用於：真人試玩與實機測試、機率與 RTP 驗算（→ ark-game-quicktest）、程式碼審查（→ ark-quality-gates）、
  規格與競品分析（→ ark-game-spec）、產新美術圖（→ ark-game-art）、功能對錯（→ 各專案的 e2e）。
metadata:
  schema_version: "1.2"
  status: active
  author: guanwenwang
  category: process
  form: executor
  domain: game
  version: "1.2.0"
  updated: 2026-12-29
  outputs:
    - { format: html, audience: human }
    - { format: data, audience: both }
  render: html
---

# ark-game-judge — 遊戲畫面評審團

請三位評審看同一套遊戲截圖，找出前端該先改什麼。評審互相看不到意見；程式數「這件事有幾個人主動講到」，
評審講的事實要對程式查證，再整理成修正計畫；改完做一次新舊盲評。

原作 guanwenwang（game-judge-panel 1.0.0）；1.1.0 預設改為 Claude 三位、報告換成修正計畫版型；1.2.0 收進 ark 上游，加遊戲類型範本、評分標準與備料契約。

## 角色與邊界

- 職責：出題、收答案、數人數、檢查引文與有沒有漏、出報告、排盲評。這些都是程式做，不靠人眼。
- 不做：不替專案拍圖（每個專案的伺服器與前端不同，由專案自己寫，要守 `references/prep-contract.md`）、不改遊戲、不判定機率。
- 評審是 AI 扮演的，看的是靜態圖。報告不能寫成真人玩家的反應，也評不到音效與手感。

## 資產地圖

| 路徑 | 用途 | 何時讀 |
|---|---|---|
| `scripts/panel.mjs` | 唯一的指令列（零相依，Node 18 以上） | 每一步 |
| `references/judge-standard.md` | **標準**：三種評審看什麼、十一個分數、怎麼判讀、怎麼排先後、節奏參考值 | 第一次用、寫計畫前 |
| `references/prep-contract.md` | **備料契約**：要拍哪些圖、量哪些數字、拍圖腳本要守住什麼、踩過的坑 | 寫或改拍圖腳本前 |
| `references/question-bank.md` | 所有題目原文；`panel.mjs` 直接讀它 | 要改題目時 |
| `examples/bingo/`、`examples/mini-game/` | 兩種類型各一套：開場範本、該拍什麼、該看什麼、一份完整的虛構答案 | 開評前先讀同類型那一份 |
| `assets/` | 空白範本 `panel.template.json`、報告樣式 `report.css` | 程式讀 |
| `scripts/tests/panel.test.mjs` | 回歸：兩套範例從開場跑到出報告，壞資料要被擋 | 改程式或題目後 |

## 七條規則（少一條，結果就不能信）

1. **各看各的。** 每位一個全新的子代理，不給看別人的答案、不用帶著這段對話的分身。做這款遊戲的人不能當評審。
2. **第一輪不提示。** 不給負責人的意見、不給數據、不給上一次的評審報告。
3. **人數只算第一輪主動講到的。** 同一位在同一個問題只算一次；第二輪是看過題目才表態，另外列。
4. **數字用量的。** 秒數、面積、字高先量好；沒量就不要寫。
5. **評審講的事實要查證。** 標「屬實／部分屬實／不屬實／查不到」再進計畫。
6. **決定權在負責人。** 原本就有的東西要拿掉、合併、搬家，一律先列出來問。產品紅線寫進 `decided`，違反的建議不排進計畫。
7. **圖給外部模型之前先問。** 預設只用 Claude 三位；負責人同意後在 `gpt_ok` 寫「誰、哪一天同意」才會多三位 GPT。只給自家截圖，不給帳號、暱稱、伺服器位址、檔案路徑、別家遊戲的素材。

## 步驟

```bash
P=.ark/skills/ark-game-judge/scripts/panel.mjs      # 舊佈局為 .kiro/skills/ark-game-judge/scripts/panel.mjs
D=output/judge/<遊戲代號>-<日期>                      # 放不進版控的目錄
node $P new $D bingo                                 # 或 mini-game；別的類型不寫
```

| # | 做什麼 | 指令 |
|---|---|---|
| 1 | 用專案的拍圖腳本備料，填好 `panel.json`，**每張圖自己打開看過** | `node $P check $D` |
| 2 | （可省）公司知識摘要 `KNOWLEDGE.md`：80～130 條事實，不寫評價、不提這款；資淺玩家不會拿到 | — |
| 3 | 第一輪：印出的三段派工指示**照抄**給三個全新的子代理，同時跑 | `node $P prompt $D 1` |
| 4 | 第二輪：對負責人的意見表態、投票。沒有 `points` 也沒有 `votes` 就跳過 | `node $P prompt $D 2` |
| 5 | 數分數 | `node $P tally $D` |
| 6 | 合併意見，程式檢查人名、條號、逐字引文、有沒有漏；有錯退回重做 | `node $P prompt $D merge` → `node $P issues $D` |
| 7 | 從答案挑出可以查的說法填進 `claims`，查證 | `node $P prompt $D facts` |
| 8 | 寫計畫 → 另一位挑毛病 → 改好存回 `out/plan.json` | `node $P prompt $D plan`、`node $P prompt $D doubt` |
| 9 | 出報告，負責人看過才動手 | `node $P report $D` |
| 10 | 照計畫改遊戲：「直接做」先改；「先看示意圖」先給圖 | — |
| 11 | 新舊盲評：`old/`、`new/` 各放約 4 張同名、同時刻、同尺寸的圖 | `node $P blind $D` → `node $P prompt $D blind` → `node $P tally $D` |

第 6～8 步各用一個全新的子代理，題目由 `prompt` 填好，叫它「讀這份檔照做」即可。GPT 三位用 `node $P gpt $D <1|2|blind>`（需要 Codex CLI）。

## 輸出格式（output）

| 檔 | 內容 |
|---|---|
| `report.html` | 一頁報告（圖已內嵌、零外部請求）：結論、分數、抓到的問題、演出長度、順序、要決定的題目、完整項目 |
| `out/issues.json` | 每個問題是誰講的，附逐字引文 |
| `out/facts.json`、`out/plan.json` | 查證結果、修正計畫（改什麼、改到多少、怎麼驗收） |

給負責人的回覆先講三件事：**最低的三個分數、兩人以上講到的問題、要他決定的題目**，再附報告位置。

## 品質守門（必做）

- [ ] `check` 說可以開始，而且每張圖都自己打開看過（程式看不出圖裡有沒有暱稱、是不是拍到動畫的中間幀）
- [ ] `issues` 沒有錯
- [ ] `plan` 裡跟事實有關的每一項都有查證結果；`doubt` 挑出的毛病逐條處理
- [ ] 報告在手機寬度不會左右捲動；數字都能在 `panel.json` 的 `facts` 找到
- [ ] 沒做、沒量到的，在回覆裡直接寫出來

## 接到一個新專案

1. 裝這支技能，讀 `references/prep-contract.md`，照專案自己的 e2e 寫一支拍圖腳本，把 `images`、`facts` 寫進 `panel.json`。
2. 評分標準要讓全隊查得到：把 `references/judge-standard.md` 匯入專案知識庫（走知識庫的匯入流程，不手寫 wiki）。
3. 專案規範加一句什麼時候要跑：新遊戲開放前、畫面大改之前與之後。
