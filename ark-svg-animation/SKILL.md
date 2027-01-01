---
name: ark-svg-animation
description: |
  原創遊戲向量美術產生器（executor，零相依 ESM，瀏覽器與 node 共用）：① 生物逐格動畫 —— 依「體型＋物種名」產生游動、被捕動畫
  （SVG 字串陣列＋meta：viewBox、錨點、身體框、碰撞參考半徑）；1.1.0 起含 humanoid 側面人形（殭屍 walk 4 格＋dead 2 格，外觀讀使用方外觀表）；② gamekit —— 魚機／slot 必要圖元素（1.0.0：描邊字、底板、撲克符號、WILD／SCATTER 徽章、12 種通用物件（1.2.0 加 5 種工具圖示：放大鏡／文件／骰子／圖表／手把）、符號框、轉輪底／框、面板、圓鈕、背景、JP 牌、Win 橫幅、FG 橫幅、FG／Bonus 進場、倍率標籤、FG 次數板、資訊列、彈窗、載入條、金幣（翻轉／噴發）、彩池跑馬燈；魚機砲台 1～5 級、子彈、網、寶珠、鎖定框、魚潮橫幅、Boss 警示；關鍵字產原創遊戲背景 scene（參考圖只取色：palette.mjs）；kit.json 產生器（ark-web-game wg_pack_assets 直接呼叫）；
  主題 theme、原創向量字形轉 path、flat profile 給 PixiJS Graphics.svg() 直接解析）；
  ③ trace（1.3.0）—— 使用者自有的連續圖 → 向量逐格動畫；④ slot 美術規範（1.4.0，references/slot-art-guide.md）—— 符號分級對應 gamekit、手機不糊、HUD、驗收清單；
  ⑤ pixi_anim（1.6.0，references/pixi-anim.md）—— 一張圖＋動作（中獎／呼吸／跳動／翻面）→ 逐格 PNG → PixiJS 圖集＋AnimatedSprite 示範頁＋AssetPack 資料夾，全程免費；
  ⑥ export_png（1.7.0）—— gamekit 素材 → 透明底 PNG，交 ark-game-art 做多狀態（待機／中獎／落下）與換色（SOP 在 ark-game-art references/from-vector.md）。同參數逐位元組相同；verify_svg.mjs 守門
  （確定性、安全、體積、循環接縫、flat 規則），pixi_check.mjs 用真的 PixiJS 比對形狀。
  用途：素材缺圖補位、Spine 魚替代、新遊戲原創 UI／符號美術、執行期補位。
  使用此 skill 當提及：SVG 動畫、向量動畫、SVG 魚、缺圖補位、素材補位、程式產生美術、生物動畫、魚種動畫、游動動畫、被捕動畫、
  原創向量圖、SVG 產生器、連續圖轉 SVG、Spine 魚替代、骨架魚替代、spritesheet 補位、gamekit、slot 美術、slot 符號、魚機 UI、
  BIG WIN 橫幅、描邊字、向量字形、符號底板、JP 牌、PixiJS Graphics SVG、flat SVG、遊戲背景、關鍵字產背景、參考圖取色、色票、
  SVG 殭屍、人形角色、倒地動畫、slot 美術規範、符號分級、高分低分符號、畫面糊、
  PixiJS 動畫、AnimatedSprite、sprite 動畫、逐格 PNG、圖集、AssetPack、符號中獎動畫、免費自建動畫、不用 Spine、透明底 PNG、圖騰素材。
  不適用於：像素點陣風格（→ ark-pixel-animation）、slot 驗證台的靜態佔位圖（→ ark-game-proto）、
  正式 Client 骨架與素材打包（→ ark-web-game）、一般網頁 UI 動效（→ ark-frontend-design）。
metadata:
  schema_version: "1.2"
  status: active
  author: paddyyang
  category: view
  form: executor
  domain: game
  version: "1.9.0"
  updated: 2027-01-01
  outputs:
    - { format: data, audience: ai }
    - { format: png, audience: human }
  render: none
---

# ark-svg-animation

> 規格／設計／計畫：kiro-cli `docs/specs/ark-svg-animation-spec.md`、`docs/designs/ark-svg-animation-design.md`、`docs/plans/ark-svg-animation-plan.md`。
> gamekit 升級計畫：kiro-cli `docs/plans/ark-svg-animation-gamekit-plan.md`（M5～M8 全部 ✅；1.0.0 起 active，造型改變照 semver 升 minor）。
> **手上有連續圖要轉向量動畫：`references/trace.md`**（圖檔軌，1.3.0）。
> **一張圖做成 PixiJS 動畫（逐格 PNG → 圖集 → AnimatedSprite，免費）：`references/pixi-anim.md`**（1.6.0）。
> **做老虎機盤面與 HUD：`references/slot-art-guide.md`**（美術規範，1.4.0：符號分級 → `frame`／`royal`／`badge`、手機不糊、驗收清單）。
> 使用方怎麼接：`references/consumer-contract.md`；體型與參數：`references/archetypes.md`；新增物種：`references/species-registry.md`；**gamekit：`references/gamekit.md`**；**背景：`references/scene.md`**。

## 體型（14 種）

| 體型 | 代表物種 | 動畫 |
|---|---|---|
| `fusiform` 紡錘魚 | 小丑魚、蝴蝶魚、獅子魚、旗魚、鮟鱇、鯒 | 擺尾＋胸鰭 |
| `shark` 鯊／鯨 | 鯊、鋸鯊、虎鯨 | 全身 S 形 |
| `ray` 魟 | 魟、光魟 | 雙翼波動 |
| `flat` 比目魚 | 比目魚 | 緣鰭行進波 |
| `puffer` 河豚 | 河豚、巨河豚 | 脹縮＋刺 |
| `crab` 蟹 | 炸彈／電磁／鑽頭／轉輪蟹 | 步足交替、螯開合、配件 |
| `lobster` 龍蝦 | 龍蝦 | 腹節擺、尾扇、觸角 |
| `cephalopod` 頭足 | 章魚 | 8 觸手行進波 |
| `jelly` 水母 | 小水母、電光水母（`arc`） | 傘體收縮、觸手拖曳、電弧 |
| `turtle` 海龜 | 海龜 | 前鰭划水 |
| `snail` 海螺 | 海螺魚 | 腹足波動、觸角 |
| `serpent` 分節長體 | 狂暴火龍（Spine 部件魚的替代） | 節鏈行進波 |
| `token` 角色徽章 | 野牛、金猴爺、孫悟空、貓魚 | 浮動＋耳／角擺 |
| `humanoid` 側面人形（1.1.0） | 殭屍魚機 25 種殭屍＋屍王三段（`ZOMBIE_201`～`ZOMBIE_237`、`ZOMBIE_KING`／`_RAGE`／`_FURY`） | **walk** 4 格（拖步、手前伸、起伏）＋**dead** 2 格（往後仰、倒地）；型態 walk／`crawl` 爬行／`boss` 屍王 |

新增物種：在 `scripts/species.mjs` 加一行（`archetype`、`size`、可選 `params`／`palette`／`variants`／`accessory`），跑 `verify_svg.mjs --strict`。
humanoid 只登錄 `params.ref`（伺服器 type），**外觀不寫進技能**：呼叫時帶 `looks`（使用方外觀表經 `looks.mjs` 轉接），設計取捨見 `references/archetypes.md`「humanoid」。

## 規範

1. **產生器只產原創向量圖**：`creature`／`asset` 不讀任何外部圖片、不臨摹公司素材（傳 `image`／`href`／`src` 參數直接拒絕）。唯一讀圖描形的入口是圖檔軌 `trace.mjs`：只處理使用者自己擁有的圖，輸出 `meta.source: 'trace'`，不進物種登錄表；來源是既有遊戲、動畫、品牌的角色時不處理
2. **確定性**：同參數＋同版號 → 逐位元組相同；動畫只用相位函式（t＝i/n），不用 `Math.random`／時間／字型
3. **安全**：輸出只有圖元（`path`／`polygon`／`ellipse`／`circle`／`polyline`／`g`）與 `<defs>` 內的漸層、裁切；沒有 script、事件屬性、外部參照、文字
4. **id 不衝突**：漸層／裁切 id＝物種種子＋外觀雜湊（變體、尺寸、朝向、配色、參數）＋狀態格號；同頁內嵌多張圖時同 id 必為同定義（`verify_svg` 驗）
5. **profile**：`texture`（預設，轉貼圖用）／`flat`（PixiJS `Graphics.svg()` 直接解析：無漸層、裁切、transform、`<g>`，polygon 改 path，上色只寫 style）；**humanoid 不提供 flat**（丟錯），一律載入時轉貼圖
6. 改 rig 或核心後跑 `verify_svg.mjs`（rc≠0 不提交）；造型改變就升版號（`meta.version`），使用方據此重建快取
7. **只增不改**：新體型不得改既有物種與 gamekit 輸出（`tests/fixtures/snapshot-1.0.0.json` 快照逐位元組守門）

## 用法

```js
import { creature } from './svg_anim.mjs';
import { asset } from './gamekit.mjs';
asset('label', { text: 'BIG WIN', size: 72, fill: 'gold', theme: 'royal-gold' });   // → { svg, meta }
asset('plate', { shape: 'shield', theme: 'deep-sea', profile: 'flat' });            // PixiJS new Graphics().svg(svg)
asset('royal', { letter: 'K' }); asset('icon', { name: 'chest', metal: 'silver' }); asset('button', { icon: 'spin' });
asset('win_banner', { tier: 'mega' });                                              // 動畫：{ svg, frames（6 格）, meta }
asset('cannon', { level: 3, profile: 'flat' });                                     // meta.anchor＝底座圓心（旋轉中心）
creature({ name: 'NEMO', length: 104, profile: 'flat' });
const { frames, meta } = creature({ name: 'SHARK', length: 160 });       // frames.swim（4 格）／frames.catch（3 格）
creature({ name: 'BOMB_CRAB', length: 104, facing: 'right', variants: ['gold'] });
// 1.1.0 humanoid：外觀來自使用方的外觀表（瀏覽器：像素版 <script> 已掛 window.ZombieGen；node：loadPixelTable(檔案)）
import { looksFromPixelTable, loadPixelTable } from './looks.mjs';
const looks = looksFromPixelTable(window.ZombieGen);
const z = creature({ name: 'ZOMBIE_234', looks });   // z.frames.walk（4 格）／z.frames.dead（2 格）；z.meta.anchor＝腳底、meta.look＝'table'
```

```bash
S=.kiro/skills/ark-svg-animation/scripts
node $S/svg_anim.mjs list                                              # 登錄的物種
node $S/svg_anim.mjs frames SHARK --length 160 [--state swim|catch] [--facing up|right] [--variant gold,twister,boss] [--json]
node $S/svg_anim.mjs gen --out out/svg [--names A,B|all] [--length 100]  # 逐格 .svg＋manifest.json
node $S/svg_anim.mjs preview --out preview.html [--names all] [--base 90] # 單檔預覽（點一下看被捕）
node $S/sheet.mjs --out out/sheets [--names all] [--length 100] [--scale 2]  # PixiJS spritesheet（每種 PNG＋JSON＋index.json）
node $S/sheet.mjs --check out/sheets [--pixi node_modules/pixi.js/dist/pixi.min.js]   # 尺寸／空白格／真的 PixiJS 讀得進
node $S/verify_svg.mjs [--expect names.txt] [--strict] [--json] [--looks zombiegen.js]   # 守門（生物＋人形＋gamekit）；0 個物種＝失敗
node $S/svg_anim.mjs frames ZOMBIE_250 --state dead --looks data/web-game/fish-multi-pixel/art/zombiegen.js   # 人形單種
node $S/gamekit.mjs --config kit.json --out art/ [--only a,b] [--list] [--profile flat]   # 產生器：<別名>.svg＋動畫格＋kit-manifest.json
node $S/gamekit.mjs list                                               # gamekit 的 kind 與 theme
node $S/trace.mjs --image storyboard.png --out out/ --name cat [--sheet]   # 圖檔軌：連續圖 → 逐格 SVG＋anim.svg＋spritesheet（見 references/trace.md）
node $S/trace.mjs --check out/                                         # 圖檔軌守門：安全、結構、viewBox 一致、非空白、體積
node $S/pixi_anim.mjs --kind badge --spec '{"type":"wild"}' --motion win --out out/wild [--pixi pixi.min.js]   # 一張圖＋動作 → 逐格 PNG＋圖集＋AnimatedSprite 示範頁（見 references/pixi-anim.md）
node $S/export_png.mjs --kind icon --spec '{"name":"yuanbao"}' --out src/yuanbao.png [--size 256]   # 透明底 PNG（--batch list.json --out-dir 批次），交 ark-game-art 做多狀態
node $S/export_png.mjs --creature SHARK --length 240 --strip --out src/SHARK-strip.png   # 生物：立繪或 --strip 游動連續圖（蟹類預設朝上、名稱未登錄 exit 1）
node $S/pixi_anim.mjs --check out/wild [--pixi pixi.min.js]              # 圖集＝JSON、每邊 ≤ 4096、非空白、有動、真的 PixiJS 讀得進
node $S/palette.mjs --image ref.jpg [--json]                           # 參考圖 → 色票（只取色，給 scene 的 palette）
node $S/gamekit.mjs preview --out kit.html [--profile texture|flat]    # 全部 kind × 4 theme
ARK_SVGA_PIXI=node_modules/pixi.js/dist/pixi.min.js node $S/pixi_check.mjs   # flat 輸出：PixiJS 與瀏覽器形狀比對
node $S/raster_compare.mjs [--out DIR]                                 # 兩個轉圖引擎逐素材比對（升級 resvg、新增素材類型後跑）
node --test $S/tests/*.test.mjs
```

**轉圖引擎（1.9.0，`raster.mjs`）**：`export_png`／`sheet`／`pixi_anim`／`trace --sheet` 預設用 resvg，沒裝或內容要瀏覽器才畫得對（`<text>`、CSS 動畫、外部資源）時自動改用 headless Chromium，都沒有 exit 3。
安裝一次：`npm i --prefix ~/.cache/ark-resvg @resvg/resvg-wasm@2.6.2`（或裝在專案 node_modules）。`ARK_SVGA_ENGINE=chrome` 強制用瀏覽器。
🔴 兩個引擎的邊緣抗鋸齒略有不同，**同一批素材不要混用**；要在舊圖上補幾張時用原本的引擎。取色、PixiJS 解析、`pixi_check` 仍需要 Chromium。

| 參數 | 說明 |
|---|---|
| `name` | 必填；決定預設體型（`*_CRAB`→crab、`*SHARK`／`*WHALE`→shark、`TWIST_`→旋風變體、`SINGLE_`／`LINE_` 去前綴）與配色種子 |
| `length` | 長軸像素（預設 100） |
| `archetype`／`params`／`palette`／`accessory`／`seed` | 覆寫 |
| `facing` | `up`（預設，頭朝 −y 俯視）／`right`（側向） |
| `frames` | `{ swim, catch }` 格數（預設 4／3） |
| `variants` | `twister`（旋風外圈）、`gold`（金色）、`boss`（淡外圈）、`glow`（光暈：亮色淡出到透明） |

`meta`：`version`、`archetype`、`viewBox`、`anchor`（身體中心 0～1）、`bodyBox`、`hitRadius`（參考值）、`fallback`（未登錄、以預設體型代替）
humanoid 另有：`form`（walk／crawl／boss）、`stage`、`ref`、`look`（`table`／`default`）、`box`（像素格）、`unit`（5）、`maxBytes`（4096／屍王 8192）、`states`；`anchor`＝腳底（地面線）水平置中；`length`／`facing` 不適用（尺寸＝外觀表的像素格 × 5、一律朝右）

## 守門 `verify_svg.mjs`

| 檢查 | 判定 |
|---|---|
| 確定性 | 同參數產兩次 sha256 相同 |
| 安全／結構 | 無 script、事件屬性、href、url(…)、style、text；`<svg>`／`<g>` 成對；開頭帶 viewBox |
| 體積 | 單格 ≤ 4 KB（humanoid 依 `meta.maxBytes`：一般 4 KB、屍王 8 KB） |
| dead 狀態（1.1.0） | 恰 2 格、兩格不同、不等於任何 walk 格、每格有整體倒地變換、viewBox 與 walk 相同 |
| flat 拒絕（1.1.0） | 不提供 flat 的體型必須丟錯，不可默默輸出缺花紋的圖 |
| 外觀表（1.1.0，`--looks`） | 登錄的 ref 在外觀表找不到＝警告（`--strict` 算失敗）；沒給表＝中性預設外觀（只列資訊） |
| 循環接縫（含 humanoid walk） | ① 等速：每一步（含最後一格 → t＝1）≤ 步長中位數 × 1.5 ② 週期：t＝1 與第一格的排序後數字集合相同（容許對稱零件換位） |
| 涵蓋 | `--expect` 清單中未登錄的列警告（`--strict` 算失敗）；0 個物種算失敗 |
| flat 規則 | 無漸層／裁切／transform／`<g>`／polygon／polyline／rgba／fill 屬性；每個圖元自帶 style、描邊有 stroke-width |
| gamekit | 每個 kind 樣本 × 4 theme × 兩種 profile：確定性、禁 `<text>`、分類預算（符號 6 KB、UI／字 8 KB、演出 12 KB、背景 16 KB；flat 2 倍）、換 theme 必變色；動畫 kind 驗接縫 |
| 覆蓋率 | `COVERAGE`：aidev 兩款老虎機素材別名 → kind；非專屬別名必須全部產得出來（角色／Logo／題材物件列為專屬，不計缺漏） |
| PixiJS 實機（`pixi_check.mjs`） | 同一張 flat SVG：Pixi `Graphics.svg()` 與瀏覽器各畫一次，遮罩擴 1 px 後互相涵蓋率 ≥ 0.95 |

## 版本

| 版本 | 日期 | 變更 |
|---|---|---|
| 1.9.0 | 2027-01-01 | 新 `raster.mjs`：SVG 轉 PNG 改 resvg（wasm）優先、Chromium 備援；沒有瀏覽器的環境也能出圖。實測 5 個符號 719→171 ms、61 種圖集 9.4→2.6 秒；**單張大圖集沒有變快**（wild 12 格 2 倍：750→1009 ms）。避開 resvg 兩個問題：曲線漸層範圍用控制點算（轉圖前在極值點切線）、畫布外的裁切群組會崩潰（逐格畫再拼）。新 `raster_compare.mjs`：203 組素材與 Chromium 比對，沒有成片差異；測試 +12 |
| 1.8.0 | 2026-12-16 | `export_png.mjs --creature`：生物立繪（swim 第 0 格）或 `--strip` 游動連續圖 → 透明底，交 ark-game-art 切格＋衍生；`*_CRAB` 預設朝上（朝右會轉 90°）、未登錄名稱回報 fallback 並 exit 1；19 種原創魚驗證；測試 +1 |
| 1.7.0 | 2026-12-16 | 新 `export_png.mjs`：gamekit 素材 → 透明底 PNG（四邊留白、有 alpha、非空白守門；`--batch`）；向量素材給 ark-game-art 前一律透明底（綠幕會染到半透明陰影，12-16 元寶實測）；測試 +2（貼邊反證）|
| 1.6.0 | 2026-12-16 | 新 `pixi_anim.mjs`＋`references/pixi-anim.md`（PixiJS 免費自建動畫 SOP）：來源 gamekit／自己的 SVG／自己的 PNG，動作 `win`／`pulse`／`bounce`／`flip` → 逐格 PNG、圖集（TexturePacker hash，多列排版每邊 ≤ 4096——一列 8396 px 在 GPU 上整張變黑，實測抓到）、AssetPack `{tps}` 資料夾、PixiJS v8 `AnimatedSprite` 示範頁（`preferWorkers: false`）；`--check` 驗尺寸、上限、非空白、有動、真的 PixiJS 解析；零相依 PNG 編碼；既有輸出逐位元組不變；測試 +5（Paddy 12-16） |
| 1.5.0 | 2026-12-06 | `icon` 加 5 種年節題材圖示 `yuanbao`（元寶）／`lantern`（燈籠）／`firecracker`（爆竹）／`cash`（銅錢）／`orange`（橘子）（aidev 捕魚福星高分符號回貢，原本以金條／寶箱／鈴代替）；`ICON_ADDED` 標 1.5.0、舊 17 種逐位元組不變；新圖示鎖 `snapshot-1.5.0-icons.json`；測試 +4（88 項） |
| 1.4.0 | 2026-12-04 | 新 `references/slot-art-guide.md` 老虎機向量美術規範：符號分級（高分 `frame` 金／銀／銅框、低分 `royal` 不加底板、WILD／SCATTER `badge` 形狀區隔）、PixiJS 手機不糊（`resolution`＋`autoDensity`、轉貼圖用顯示尺寸 × resolution）、HUD 版面、驗收清單（2／3 倍解析度截圖、剪影圖）；來源 slot-bot 宙斯試做＋業界文章；程式與輸出不變 |
| 1.3.0 | 2026-12-04 | 圖檔軌 `trace.mjs`（零相依核心 `traceStoryboard`，瀏覽器與 node 共用）：連續圖 → 向量逐格動畫。格數自動偵測（純色底看留白、場景底看分隔線）、`key` 去背或保留場景、挑色保留小面積醒目色、每色描自己的區域並向後畫的顏色墊 2 px（不露縫）、`--erase` 抹格號、`--order` 重排、`--sheet` 出 PixiJS spritesheet、`--check` 守門；規範 1 改為「產生器不讀圖，trace 是唯一讀圖入口」；`sheet.mjs` 匯出 `render`；生物與 gamekit 輸出逐位元組不變（11-19 原為 1.1.0 patch，遺失後 12-04 依交付包補回、順延 1.3.0；`VERSION` 仍為 1.0.0，trace 另有 `TRACE_VERSION`）；測試 68 項 |
| 1.2.0 | 2026-12-04 | `icon` 加 5 種工具圖示 `lens`／`doc`／`dice`／`chart`／`gamepad`（後台選單站別圖示，aidev GameStudio／Game360 回貢）；`ICON_ADDED` 標版號、1.0.0 快照排除新圖示（舊 12 種逐位元組不變）；新圖示另鎖 `snapshot-1.2.0-icons.json`；測試 +4 |
| 1.1.0 | 2026-11-24 | 🧟 `humanoid` 側面人形（walk／`crawl`／`boss` 三型態）＋ **dead** 狀態（2 格：往後仰、倒地）、`figure.mjs` 組格；殭屍魚機 25 種＋屍王三段登錄（只登 `ref`，外觀由使用方外觀表帶入，`looks.mjs` 轉接像素色盤表）；`draw.mjs` 加 `slimSvg`（屬性提到根、座標取整、筆寬量化）、path `A` 指令；修預覽 4 處（屍王倒地只留 2 件殘骸、連環電鑽第二支鑽移到下方、爬行屍倒地改前傾＋仰躺、小孩條紋改 3 條寬紋）；一般殭屍 ≤ 4 KB（最大 3.96 KB）、屍王 ≤ 8 KB（最大 6.55 KB）；humanoid 不提供 flat（走載入時轉貼圖）；verify 加 dead／flat 拒絕／`--looks`；舊物種與 gamekit 快照逐位元組不變；測試 77 項 |
| 1.0.0 | 2026-11-17 | 🎉 轉 active 進列車（aidev 複驗通過）：撲克字同色系底板自動改金字＋`color` 錯誤訊息、金幣噴發改四周放射且全程在框內、彩池跑馬燈改上下兩列（級別字放大、`labelSize`、預設 600×170）；測試 62 項 |
| 0.11.0 | 2026-11-17 | `scene`：關鍵字（中英）→ 原創遊戲背景（10 種氛圍、7 種地標、地形／植物／粒子共 25 種元素，`meta.recipe` 回報解析結果與不認得的詞）；`palette.mjs` 參考圖取色（k-means，只取色、圖用完即刪）＋`palette` 覆寫；測試 58 項 |
| 0.10.0 | 2026-11-17 | aidev 回饋缺的 10 項：`fg_intro`🎞️、`multiplier`、`fg_counter`、`info_bar`、`dialog`、`loading_bar`、`coin_burst`🎞️（一次性）、`jp_marquee`🎞️、`tide_banner`🎞️、`boss_warning`🎞️；數字一律可空槽；接縫檢查忽略色碼；共 30 種 kind；測試 53 項 |
| 0.9.0 | 2026-11-17 | aidev 回饋（字與 FG）：粗體字預設（`BOLD` 1.55、撲克字 1.85，實心可辨識）＋`weight` 參數，字距隨粗細加寬、`boldText` 精準縮進框內；FG 橫幅加高 760×280、徽冠、次數槽（`sub: ''`＝空槽）；測試 47 項 |
| 0.8.0 | 2026-11-17 | 對照 aidev 神燈寶藏並排補選項：寶箱 `metal` 改箱體（金／銀／木）、`royal` 的 `plate`／`plateColor`（整組符號同底板）、執行期文字空槽（`jp_plate` `value: ''`、`fg_banner` `text: ''`）；slot 範例改全 arch 底板＋JP 空槽；測試 43 項 |
| 0.7.0 | 2026-11-17 | gamekit M7：魚機 `cannon`（1～5 級）、`bullet`、`net`（一次性動畫）、`bead`、`lock`（循環）；產生器 CLI `--config kit.json`（wg_pack_assets 0.13.0 直接呼叫）＋ `assets/` 兩份範例；接縫一律比 flat；🔴 `badge` 參數 `kind` 改名 `type`；測試 40 項 |
| 0.6.0 | 2026-11-16 | gamekit M6：`royal`、`badge`、`icon`（12 種）、`frame`、`reel_bg`、`reel_frame`、`panel`、`button`、`bg`、`jp_plate`、`win_banner`（動畫）、`fg_banner`、`coin`（動畫）；`assetPhase`、`COVERAGE`（aidev 兩款非專屬 100%）；flat 光暈改多層同心；`g` 支援等比縮放；測試 34 項 |
| 0.5.0 | 2026-11-16 | gamekit M5：核心抽成 `draw.mjs`（生物 texture 輸出逐位元組不變，快照守門）、`flat` profile（PixiJS 8.6.6 `Graphics.svg()` 相容）、原創向量字形 `glyphs.mjs`（A–Z、0–9、符號）、`themes.mjs`（4 組原創配色）、`gamekit.mjs`（`label`、`plate`）、`pixi_check.mjs`；測試 29 項 |
| 0.4.0 | 2026-11-16 | 畫質：參考 fish-bot 作法（只取做法，不取其素材配色）—— 放射漸層立體感、三圓眼睛（眼白＋瞳孔＋反光）、紡錘魚貝茲身形＋尾鰭繞尾柄旋轉＋花紋裁切在身體內、`glow` 變體；id 含外觀雜湊、verify 驗同頁 id 定義不衝突；測試 21 項 |
| 0.3.0 | 2026-11-16 | M3：`sheet.mjs`（headless Chromium 一次截圖＝拼圖、TexturePacker hash JSON 含 anchor 與 animations、PNG 自解碼驗非空白、`--pixi` 用真的 PixiJS 解析）、references 三份；測試 17 項 |
| 0.2.0 | 2026-11-16 | M2：其餘 10 種體型、物種登錄表 33 種、`list`／`gen`／`preview`、boss 外圈調淡；測試 14 項 |
| 0.1.0 | 2026-11-16 | M1：核心（確定性、配色、變體、被捕曲線、facing）、3 種體型、守門與 10 項測試（每項反證會紅） |
