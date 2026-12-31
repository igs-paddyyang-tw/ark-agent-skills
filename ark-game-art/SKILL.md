---
name: ark-game-art
description: |
  Ark web game 點陣美術產圖 executor：**給素材、產新圖**。一張立繪或連續圖（純色底或透明底的 PNG）→ 去背成真 alpha
  （邊緣解混色不鋸齒、去溢色）→ 切格或決定性衍生多狀態（idle／hurt／attack／jump／death／bob）→ 換色變體 →
  PixiJS v8 圖集（png＋json，trim＋anchor）＋manifest＋AssetPack 資料夾＋離線預覽 → 機器驗收（key 殘留、被裁、地面漂移、空格）。
  需要部件真的在動的新姿勢時，另有 AI 狀態列：腳本備好身分參考圖、版面導引圖與提詞，產圖交給手上任何可吃參考圖的影像模型，回來再去背切格。
  AI 步驟以外全部決定性（同環境同輸入逐位元組相同）、零費用、只需 Pillow＋NumPy。
  使用此 skill 當提及：遊戲美術產圖、素材產新圖、角色去背、綠幕去背、chroma key、sprite 切格、連續圖切圖、一張圖做角色動畫、
  受擊動畫、攻擊動畫、死亡動畫、瀕死動畫、魚游動、魚被打、魚快死亡、魚種動作、蟹橫走、水母、魟魚、海龜、Boss 登場／覺醒／狂暴、功能蟹蓄力、冰凍／麻痺／燃燒、史萊姆分裂、角色待機呼吸、換色、調色盤替換、palette swap、小怪變體、稀有度配色、sprite sheet 打包、
  PixiJS 圖集、角色圖集、AI 產 sprite、新素材產圖包、UI 素材盤點、功能素材清單、合併圖重畫、狀態列產圖、sprite-gen、美術 QA、去背殘邊、slot 圖騰動畫、符號待機／中獎／落下、稀有度配色。
  不適用於：像素點陣風格的程式繪製與色盤統一（→ ark-pixel-animation）、向量原創美術與 slot／魚機 UI 元素、單圖符號的中獎／呼吸／翻面
  （→ ark-svg-animation）、正式 Client 素材打包與版控（→ ark-web-game）、照片或複雜背景的去背（本 skill 只吃純色底）、骨架動畫。
metadata:
  schema_version: "1.2"
  status: active
  author: paddyyang
  category: view
  form: executor
  domain: game
  version: "1.8.0"
  updated: 2026-12-31
  outputs:
    - { format: png, audience: human }
    - { format: data, audience: ai }
  render: none
---

# ark-game-art — 給素材、產新圖（Ark web game 點陣美術）

美術給一張圖，遊戲要的是一整套「引擎能直接吃」的東西：透明底、每格對齊、各狀態齊全、幾種配色、一份說清楚格子與速度的資料。
這個 skill 把中間全部接起來，而且**除了「請影像模型畫新姿勢」那一步，全程決定性、免費、可重產**。

## 角色與邊界

職責：點陣素材（插畫、手繪、AI 圖）的去背、切格、狀態衍生、換色、打包、驗收。
不做：不畫原創向量圖、不做像素化與色盤統一、不處理照片去背、不代管任何影像模型金鑰、不自動解「部件各自動」——那是 AI 狀態列或骨架動畫的事。

## 三條路徑，先選對

| 你手上有 | 你要 | 走 | AI？ |
|---|---|---|---|
| 一張立繪 | 待機、受擊、攻擊、跳、倒下（整體變形就夠） | **still**：`art_run.py`（自動） | 否 |
| 一張連續圖／sprite sheet | 照原樣切成逐格、對齊、打包 | **sheet**：`art_run.py --states walk:6` | 否 |
| 一張立繪 | 邁步走路、揮劍、施法等**新姿勢** | **AI 狀態列**：`art_prompt.py` → 影像模型 → `art_run.py --from-raw` | 只有產圖那一步 |

三條路徑都可加換色變體；產物格式完全相同。

## 資產地圖

| 路徑 | 用途 | 何時用 |
|---|---|---|
| `scripts/art_run.py` | **一鍵管線**：去背→切格或衍生→變體→圖集→QA；`--from-raw` 接 AI 狀態列 | 預設入口 |
| `scripts/art_cutout.py` | 純色底 → 真 alpha（邊框取 key、硬切＋軟邊解混色、清內洞、despill） | 單獨去背、調門檻 |
| `scripts/art_slice.py` | 連續圖 → 逐格（自動找空白或 `--grid`）、統一格子、腳底對齊 | sheet 路徑；格數不符即擋 |
| `scripts/art_derive.py` | 一張立繪 → 多狀態逐格（配方可自訂） | still 路徑 |
| `scripts/art_recolor.py` | 換色變體（色相旋轉＋範圍限定，或指定色對映；可保護色） | 小怪換色、稀有度 |
| `scripts/art_prompt.py` | AI 狀態列準備：選 key、身分參考圖、版面導引圖、每列提詞 | 需要新姿勢時 |
| `scripts/art_pack.py` | 逐格 → PixiJS 圖集（trim＋shelf 排版）＋manifest＋`assetpack/<id>{tps}/`＋preview.html | 單獨重打包、改 fps |
| `scripts/art_qa.py` | 驗收 QA-01～08 ＋ 各狀態 GIF ＋ contact.png | **交付前必過** |
| `scripts/art_pixi_check.py` | （選用）真的 PixiJS v8 解析圖集：格數、trim 還原、anchor | 有 playwright＋pixi.min.js 時 |
| `scripts/_art.py` | 共用影像函式（非 CLI） | 被上面各支匯入 |
| `scripts/tests/test_art.py` | 回歸：CLI 契約、決定性、失敗即擋、換色範圍、QA 守門 | 改任何腳本後 |
| `references/pipeline-contract.md` | run 目錄、各站 I/O、exit 碼、frames.json／manifest.json 形狀 | 接下游、除錯 |
| `references/pixijs-usage.md` | PixiJS v8 載入與狀態切換、面向、trim、AssetPack、ark-web-game 接法 | 寫 client 時 |
| `references/derive-recipes.md` | 衍生參數表、內建配方、自訂狀態 | 要新狀態或調手感 |
| `references/ai-row-workflow.md` | AI 狀態列為什麼這樣做、key 選法、產完怎麼看、常見修法 | 走 AI 路徑前 |
| `references/from-vector.md` | **向量原創符號 → 多狀態圖騰**（ark-svg-animation `export_png.mjs` → 本 skill）：步驟、配方、踩過的坑 | 做老虎機圖騰時 |
| `scripts/art_split.py` | **素材表依輪廓切**（1.3.0）：很多角色一張圖 → 每個角色一張透明 PNG＋`split.json`（面板／列／欄） | AI 圖鑑表、排得不整齊的素材表 |
| `scripts/art_merge.py` | 多個 frames 目錄（切格＋衍生）以 anchor 對齊合成一份（1.2.0；`art_run --derive` 會自動呼叫） | 一隻魚只要一份圖集 |
| `recipes/fish.json` | 魚機配方 21 個（1.5.0）：移動 swim／turn／paddle／pulse／flap／crab_walk；反應 hit／boss_hit／dying；死亡 death／death_big／trigger；共用 freeze／shock／burn；功能蟹 charge；Boss enter／attack／awaken／rage；史萊姆 split | 魚種游動、受擊、快死亡、死亡 |
| `references/creature-actions.md` | **生物 × 動作對照**（1.5.0）：哪種生物用哪些狀態、指令、client 切換規則、AI 狀態列做蟹腳／觸手 | 補魚種時先看 |
| `recipes/slot-symbol.json` | 老虎機符號配方：idle（呼吸）／win（放大閃白搖擺）／land（落下回彈） | `art_run.py --recipes` |
| `references/q-sheet-workflow.md` | AI 素材表 → 每隻一份圖集（112 隻 Q 版魚實例、判準） | 拿到一整張素材表時 |
| `references/prompts.md` | 產素材的提詞集（重出純綠底、Q 版魚種表、單一立繪、底色怎麼選） | 請影像模型產素材前 |
| `references/theme-swap-prompts.md` | **換美術主題提詞全集**（1.6.0）：一台 11 張圖（符號、背景、細框、標題、魚場、砲台、操作列、收集條、命中序列、Bonus 盤、Bonus 演出字）的模板、共同規則、產回來的坑 | 老虎機／魚機整台換主題 |
| `references/feature-art-kit-sop.md` | **產品功能新素材產圖包 SOP**（1.7.0）：競品盤點 → 規格先行 → 清單（只加在最後）→ 依功能出包（合併圖＋編號＋單張＋AI 提詞＋位置示意＋kit.json）→ 人產圖 → 放回；前端有圖用圖、沒圖程式畫 | 產品加功能、要原本沒有的新 UI 圖時 |
| `examples/prompts/` | 實際用過的提詞全文：`fishslot-zeus.txt`、`fishslot-rabbit.txt`（Paddy 12-16～17）、`fish-anime-60.txt`（60 隻魚種換動漫風，1.6.1） | 照抄改主題字 |
| `references/gallery.md` | 範例成果與做法對照（圖騰、19 種原創魚、112 隻 Q 版魚） | 找參考、對照效果 |
| `examples/gallery/` | 上面那些成果的縮圖與動圖 | 看效果 |
| `references/credits.md` | 參考來源（sprite-gen 流程觀念，未複製程式碼）與授權 | 對外說明時 |
| `examples/` | `make_sample.py`（原創範例角色）、`material/` 三張素材、`demo.sh`、`expected/` 預期產物 | 第一次用、對照結果 |

依賴：Python 3.10+、Pillow、NumPy（scipy 有就用，沒有自動退回）。`art_pixi_check.py` 另需 playwright 與本機 pixi.min.js。

## 任務

### 一鍵（still／sheet）

```bash
S=.ark/skills/ark-game-art/scripts        # 舊佈局為 .kiro/skills/ark-game-art/scripts
python $S/art_run.py hero.png --run runs/hero --name hero --size 128                      # 立繪 → 5 狀態
python $S/art_run.py hero-walk.png --run runs/hero-walk --name hero --states walk:6        # 連續圖 → 切格
python $S/art_run.py slime.png --run runs/slime --name slime --variant fire:hue=-30 --variant ice:hue=170:only=80-160
```

不要為了格數、fps、門檻先停下來問：用預設跑完，看 `atlas/preview.html` 與 `atlas/qa/contact.png` 再調。

| 參數 | 預設 | 說明 |
|---|---|---|
| `--mode` | auto | 去背後切得出多格 → sheet，否則 still |
| `--states` | still：`idle,hurt,attack,jump,death`；sheet：每列一個狀態 | sheet 用 `名稱:格數`，總格數要等於實際切出格數 |
| `--size N` | 原尺寸 | still：主體最長邊縮到 N px（建議＝遊戲內顯示高度 × 2） |
| `--pixel` | 關 | 像素風素材：最近鄰、不產生半透明邊 |
| `--facing` | right | 素材面向；影響攻擊前衝與後仰方向 |
| `--key` | auto | 邊框取背景色；邊框非單一色時必須指定 |
| `--variant` | 無 | `名稱:hue=度[:only=色相起-迄][:sat=…][:val=…]`，可多個 |
| `--grid CxR` | 自動 | 格線整齊的 sheet 用等分最穩 |
| `--derive` | 無 | sheet：切格後從第 1 格衍生這些狀態（例 `hit,death`），以 anchor 對齊合成**一份圖集**（1.2.0） |
| `--recipes` | 內建 | still：自訂或新增狀態的配方 JSON（例 `recipes/slot-symbol.json`；格式見 `references/derive-recipes.md`）；換色變體會用同一份配方重衍生 |

### AI 狀態列（要新姿勢）

```bash
python $S/art_prompt.py hero.png --run runs/hero-ai --name hero --states walk:6,attack:5 --style "厚塗卡通，粗黑描邊"
python $S/art_run.py --from-raw runs/hero-ai        # 等 raw/<state>.png 都產好再跑
```

兩行指令之間是唯一的 AI 步驟：每個狀態以 `ref/base.png`＋`guides/<state>.png` 當參考圖、`prompts/<state>.txt` 當提詞，
交給影像模型，產出存成 `raw/<state>.png`。

一次只產**一個狀態的一橫列**；raw 沒齊就不打包。細節與修法見 `references/ai-row-workflow.md`。

### 驗收與交付

1. `art_run.py` exit 0（QA 無 P0／P1）才交付；exit 1 照訊息調參數重跑，exit 2 修輸入
2. 人看兩樣：`atlas/qa/<state>.gif`（動起來對不對）、`atlas/qa/contact.png` 右半 key 色底（有沒有殘邊）
3. 交付 `atlas/` 整個目錄；client 接法見 `references/pixijs-usage.md`
4. 素材與 `run` 的指令一起留存——同一環境同指令可逐位元組重產（Pillow／NumPy／scipy 版本不同時像素可能微差，格數、manifest 結構不變），不需要把中間檔進版控

## 輸出格式（output）

```
<run>/atlas/
├─ <id>.png ＋ <id>.json     PixiJS 圖集：frames{}（trimmed、spriteSourceSize、sourceSize、anchor）、animations.<state>[]、meta
├─ manifest.json             cell、anchor、states{frames,fps,loop}、atlas sha256、key、pixel
├─ assetpack/<id>{tps}/      逐格 PNG（丟進 AssetPack raw-assets/）
├─ preview.html              離線預覽：切狀態、調 fps、棋盤／深／淺／key 色底
└─ qa/<state>.gif、contact.png、qa-report.json（verdict: pass｜needs-fix｜fail）
```
變體在 `<run>/atlas-<變體名>/`，結構相同、動畫名相同。回報時給：圖集尺寸、各狀態格數與 fps、QA verdict、需人工看的點。

## 範例

### 輸入
`examples/material/kitsu-still-green.png`（256×256 綠幕立繪），要 5 個狀態加一套冰色變體：

```bash
python scripts/art_run.py examples/material/kitsu-still-green.png --run out/still --name kitsu --size 128 --variant ice:hue=170:only=10-50
```

### 期望輸出

```
✅ 去背 key=#00FF00，主體 26%
   模式 auto → still
✅ 逐格 idle×8、hurt×4、attack×6、jump×8、death×8
✅ 變體 ice
✅ kitsu：圖集 814×804 · QA pass（P0:0 P1:0 P2:0）→ out/still/atlas
✅ ice：圖集 814×804 · QA pass（P0:0 P1:0 P2:0）→ out/still/atlas-ice
```
產物對照 `examples/expected/still-atlas/`（圖集、manifest、contact.png、idle.gif、attack.gif）；換環境時圖集像素可能與範例差幾個位元組，看格數、QA verdict 與 contact.png，不比位元組。三條路徑一次跑完：`sh examples/demo.sh`。

## 版本

| 版本 | 日期 | 內容 |
|---|---|---|
| 1.8.0 | 2026-12-31 | 效能改寫，輸出像素不變：衍生與換色只算看得到的像素、逐格最多 8 條執行緒、中間檔改低壓縮、棋盤底快取。1024 立繪 34 格（32 執行緒主機）：衍生 5.8→0.55 秒、換色 6.0→0.33 秒、全程 17.6→6.6 秒；六組素材 1,307 個產物新舊逐像素相同。`frames/` 與 `assetpack/` 的 PNG 約大兩成，圖集位元組不變；介面與 `frames.json` 格式不變。測試 T11（已反證） |
| 1.7.0 | 2026-12-18 | 新 `references/feature-art-kit-sop.md`（產品功能新素材產圖包：六步流程與出口條件、包格式契約 9 項、提詞規則、前端缺圖退回、驗收；來源 bingo-bot MVP 10 件＋V1 收集冊 35 件）；description 加觸發詞；腳本不變 |
| 1.6.1 | 2026-12-17 | 提詞參考擴充：`prompts.md` 加 P-6（現有魚種表換畫風：參考圖兩版、朝向、共用段＋每格一句、不透明句）與底色表兩列；`q-sheet-workflow.md` 判準 6～11（半透明／發光透綠、`--reach 16` 回原圖重切、綠色殘留量法、`--join` 依表、Boss `--size 192`、TG 照片壓縮）；新 `examples/prompts/fish-anime-60.txt`、`examples/gallery/fish-anime-60.jpg`；腳本不變 |
| 1.6.0 | 2026-12-17 | 新 `references/theme-swap-prompts.md`（老虎機／魚機換主題 11 張圖的提詞模板、共同規則：數字由程式寫、框上緣留給標題、特效中間鏤空；產回來的坑：暖色光暈色差還原、淡出幀合成、空幀）；新 `examples/prompts/`（捕魚宙斯、捕魚金兔實際提詞全文）、`examples/gallery/theme-swap.jpg`；`prompts.md` 加 P-5 指路 |
| 1.5.0 | 2026-12-17 | `recipes/fish.json` 擴到 21 個狀態（turn、paddle、pulse、flap、crab_walk、boss_hit、death_big、freeze、shock、burn、charge、trigger、enter、attack、awaken、rage、split）；`art_derive` 新參數 `split`（一分為二）；`art_prompt` 認得生物動作 swim／crab_walk／pulse／flap／paddle，`crab_walk` 自動俯視；新 `references/creature-actions.md`、`examples/expected/ai-row-creatures/`（紅蟹、章魚提詞與導引圖）、`examples/gallery/creature-states.png`；測試 T10（已反證）|
| 1.4.0 | 2026-12-17 | `recipes/fish.json` 加 `dying`（瀕死循環 8 格 6 fps：慢擺、往腹側歪＝翻肚前兆、紅光一明一暗、去飽和；client 在低血量時切換，死亡再切 `death`）；Q 版魚實測 swim／hit／death／dying QA pass；測試 T8 擴到 dying（已反證）|
| 1.3.0 | 2026-12-16 | 新 `art_split.py`（素材表依輪廓切，面板／列／欄命名，`--join`、`--split-x`）；`recipes/fish.json` 加 `swim`；新 `references/q-sheet-workflow.md`、`prompts.md`、`gallery.md` 與 `examples/gallery/`、`examples/material/qfish-sheet-green.jpg`（Paddy 提供）；112 隻 Q 版魚實測 QA／PixiJS 112／112；測試 T9（投影切格只切出 3 格的交錯表，art_split 切出 6 個）|
| 1.2.0 | 2026-12-16 | 新 `art_merge.py`＋`art_run --derive`：切格（游動）＋衍生（受擊、死亡）合成一份圖集；新 `recipes/fish.json`；`from-vector.md` 加魚種章節（ark-svg-animation 1.8.0 `export_png --creature`、蟹類朝上）；19 種原創魚驗證 38／38 QA pass、PixiJS 解析全過；測試 T8（已反證）|
| 1.1.0 | 2026-12-16 | `art_run.py --recipes`（still 路徑自訂配方，換色變體同配方重衍生）；新 `recipes/slot-symbol.json`（idle／win／land）與 `references/from-vector.md`（ark-svg-animation `export_png.mjs` → 多狀態圖騰 SOP）；測試 T7（三狀態 QA pass、未知狀態 exit 2，已反證）|
| 1.0.1 | 2026-12-16 | `art_pixi_check.py` 圖集路徑給相對路徑時崩潰（`as_uri` 只吃絕對路徑）→ 先轉絕對；kiro-bot 做圖騰時抓到 |
| 1.0.0 | 2026-12-16 | 首版（Paddy 交付，kiro-bot 收進上游：決定性說明改為「同環境」——AIPC 實測換 Pillow／NumPy 版本後圖集與 expected 不同位元組，格數與 QA 相同）：去背／切格／衍生 6 狀態／換色／trim 圖集＋manifest＋AssetPack＋預覽／QA-01～08／AI 狀態列準備與 from-raw／PixiJS v8 實測／測試 T1–T6 |
