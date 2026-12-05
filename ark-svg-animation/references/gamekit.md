# gamekit —— 魚機／老虎機必要圖元素（0.5.0 起）

> 規格 kiro-cli `docs/specs/ark-svg-animation-spec.md` §7；計畫 `docs/plans/ark-svg-animation-gamekit-plan.md`。
> 原則：**通用元素收進 kit，遊戲專屬角色留在各專案**（豬、狼、神燈、貓等角色不進上游；生物走 `creature()`）。

## 介面

```js
import { asset, KINDS, SAMPLES, THEMES } from './gamekit.mjs';
const { svg, meta } = asset('label', { text: 'MEGA WIN', size: 72, fill: 'gold', theme: 'neon-night' });
// meta：{ version, kind, alias, category, w, h, anchor, theme, profile }
```

| 共同參數 | 說明 |
|---|---|
| `theme` | `royal-gold`（預設）／`jade-jungle`／`deep-sea`／`neon-night`，或覆寫物件 `{ base: 'deep-sea', primary: { main: '#123456' } }` |
| `profile` | `texture`（預設：轉貼圖、wg_pack_assets → WebP）／`flat`（PixiJS `new Graphics().svg(svg)` 直接用） |
| `alias` | 輸出別名（對應 `assets.yaml` 的圖名）；不給就用 kind 預設 |

## kind（0.10.0，30 種）

| kind | 參數 | 分類（預算） |
|---|---|---|
| `label` | `text`（必填）、`size` 字高 px（64）、`weight`（粗細倍率，預設 1.55）、`fill`（`'gold'｜'silver'｜'bronze'`＝金屬漸層，或色碼）、`ink`、`outline`、`spacing` | text（8 KB） |
| `plate` | `shape`：`arch`／`circle`／`shield`／`diamond`；`color`：`'primary'｜'accent'｜{ main, dark, light }`；`rim`；`size`（256） | symbol（6 KB） |
| `royal` | `letter`：A／K／Q／J／10／9（字色固定、描邊與寶石跟 theme）；`color`（色碼字串）覆寫；`plate`＋`plateColor`（放進底板；字色與底板同色系時自動改金字，1.0.0）；`size` | symbol |
| `badge` | `type`：wild／scatter／free／bonus（0.7.0 起；原 `kind` 與 kit 設定撞名）；`text` 覆寫字；`shape`／`color` 覆寫底板 | symbol |
| `icon` | `name`：crown／gem／chest／coin／key／bell／trophy／star／seven／goldbar／clover／heart；1.2.0 起加工具圖示 lens／doc／dice／chart／gamepad（後台選單用）；1.5.0 起加年節題材 yuanbao 元寶／lantern 燈籠／firecracker 爆竹／cash 銅錢／orange 橘子；`metal`（chest 材質：gold 金箱／silver 銀箱／bronze 木箱，0.8.0 起改箱體）；`plate`（放進底板） | symbol |
| `frame` | `level` 1～3（銅／銀／金；2 級角釘、3 級寶石）；`metal` 覆寫 | symbol |
| `reel_bg` | `cols`、`rows`（1～8）、`cell`（120）、`gap`（6） | ui（8 KB） |
| `reel_frame` | 同上＋`border`（28）、`metal`；四條邊分開畫（Pixi 不支援挖洞路徑） | ui |
| `panel` | `w`、`h`、`r` | ui |
| `button` | `icon`：spin／auto／plus／minus／turbo／stop；`size`（spin 200、其他 120） | ui |
| `bg` | `motif`：rays／stars／sea；`w`、`h`（720×1280） | bg（16 KB） |
| `jp_plate` | `tier`：Grand／Major／Minor／Mini（色取 theme.jp）；`value`（有給就兩行：級別＋金額；`''`＝級別帶＋空金額槽，數字由遊戲執行期疊上） | ui |
| `win_banner` | 🎞️ `tier`：big／mega／super；`text` 覆寫；6 格（放射光一循環轉 30°＋閃光） | fx（12 KB／格） |
| `fg_banner` | `text`（FREE GAMES；`''`＝空橫幅，字由遊戲疊）、`sub`（例 `×10`；`''`＝空次數槽）、`w`／`h`（760×280）；0.9.0 起有徽冠、緞帶佔 50% 高 | fx |
| `coin` | 🎞️ `size`（64）；6 格翻轉 | fx |
| `cannon` | `level` 1～5（1 單管銀、2 雙管、3 三管、4 加側翼、5 加光環）；`size`＝高（140）；砲管朝上，`meta.anchor`＝底座圓心（旋轉中心） | symbol |
| `bullet` | `size`（32）、`color` 覆寫 | symbol |
| `net` | 🎞️ 一次性（`loop:false`）6 格：張開＋淡出，最後一格＝t＝1；`size`（160）、`color` | fx |
| `bead` | `size`（60）、`color` | symbol |
| `lock` | 🎞️ 循環 4 格：四個角括號轉 90°＋中心脈動；`size`（120）、`color` | fx |


**0.10.0 新增（aidev 回饋 §2；數字欄位不給＝空槽，由遊戲執行期疊字）**

| kind | 參數 | 分類 |
|---|---|---|
| `fg_intro` | 🎞️ 6 格（16 道光轉 22.5°）；`mode` free／bonus、`text`、`count`（次數圓章）、`unit`（SPINS）、`w`／`h`（720×520） | fx |
| `multiplier` | `value`（2～100，可帶 ×；依倍率分色）、`shape` burst／pill、`color`、`size`（128） | symbol |
| `fg_counter` | `label`（FREE SPINS）、`value`、`w`／`h`（300×120） | ui |
| `info_bar` | `labels`（1～5 格，預設 WIN／BALANCE／BET）、`values`、`w`／`h`（720×110） | ui |
| `dialog` | `title`、`buttons` 0／1／2、`buttonText`、`close`（關閉鈕，預設有）、`w`／`h`（560×360） | ui |
| `loading_bar` | `value` 0～1、`part` all／track／fill（遊戲自己裁 fill 長度）、`w`／`h`（480×56） | ui |
| `coin_burst` | 🎞️ 一次性 8 格，從中央往四周放射、全程在框內（1.0.0）；`count`（1～40）、`seed`、`size`（360） | fx |
| `jp_marquee` | 🎞️ 4 格燈泡追逐；上排級別字（`label`、`labelSize`）＋下排數字槽（`value`）；`tier`、`w`／`h`（600×170，1.0.0） | fx |
| `tide_banner` | 🎞️ 6 格兩層浪捲動一個波長；`text`（FISH TIDE）、`w`／`h`（720×220） | fx |
| `boss_warning` | 🎞️ 4 格脈動；`text`（WARNING）、`color`、`w`／`h`（720×200） | fx |

**0.11.0 新增**：`scene`（`keywords` 必填，`w`／`h`、`seed`、`palette`、`elements`、`vignette`）—— 見 `references/scene.md`。

🎞️ 動畫 kind：`asset()` 回 `{ svg（第 0 格）, frames, meta.frames, meta.loop }`；`frames` 參數改格數；`assetPhase(kind, spec, t)` 取任意相位。
海底背景用 `bg`（`motif: 'sea'`）；魚種本身走 `creature()`。

## 產生器（kit.json）

```json
{ "theme": "royal-gold", "profile": "texture",
  "assets": { "sym_AA": { "kind": "royal", "letter": "A" }, "win_big": { "kind": "win_banner", "tier": "big" } } }
```

```bash
node gamekit.mjs --config kit.json --out art/            # art/<別名>.svg；動畫另有 <別名>_<i>.svg；kit-manifest.json（尺寸、錨點、格數）
node gamekit.mjs --config kit.json --list                # 別名 寬x高 [×格數]
```

- 範例：`assets/kit.slot.example.json`（一款老虎機整套 31 個別名）、`assets/kit.fish.example.json`（魚機 17 個）
- **ark-web-game `wg_pack_assets`（0.13.0 起）**：`assets.yaml` 的 `sources.art.generator` 指到 `kit.json` 就會呼叫本產生器（同一個 skills 根目錄下找 `ark-svg-animation`），再照常轉 WebP、打包
- 壞設定（空的 assets、未知 kind、參數錯、`--only` 指到不存在的別名）一律 rc＝2 並列出是哪個別名

## 覆蓋率（`COVERAGE`）

aidev 兩款老虎機＋兩款魚機的素材別名對照 kind（`verify_svg` 每次都跑）：

| 遊戲 | 別名數 | kit 產得出 | 專屬（不收） |
|---|---|---|---|
| 神燈寶藏 magic-lamp | 34 | 31 | 3：Logo、魔毯、彎刀 |
| 豬來蓋福 huffnpuff | 45 | 27 | 18：Logo、三隻豬角色、狼演出、房屋／房間、磚木稻草、工具箱、捲尺 |
| 魚機 fish | 7 | 6（砲台 3 級、子彈、網、背景） | 1：魚種（走 `creature()`） |
| 貓魚 cat-fish | 7 | 3（砲台、子彈、寶珠） | 4：主角貓、對手、南瓜、魚種 |

**專屬的原則**：角色、Logo、題材物件留在各專案（換一款遊戲就不通用）；kit 只收「每款老虎機都有」的東西。

## 字形（`glyphs.mjs`）

- 0.9.0 起 kit 內的字一律粗體（`kit/util.mjs` 的 `BOLD`＝1.55、撲克字 `ROYAL_WEIGHT`＝1.85）；`measure(str, { weight })` 字距會加 (weight－1)，`boldText()` 依「筆畫＋外框」精準縮進框內、空字串回 null（空槽）

- 原創切角筆畫字：A–Z、0–9、空白與 `+ - × . , ! ? : / % $ ¥ #`；小寫自動轉大寫
- 格線 寬 0..4 × 高 0..6，筆畫是中心線；`layoutText(str, { x, y, size, align, spacing })` 回筆畫座標，`measure(str)` 回字寬
- 未支援字元直接丟錯並列出字元 —— **中日文不內建**：使用方自備 path，或在自己的專案用字型（承擔換機器字型不同的風險）
- texture：兩層 stroke path（`stroke-linejoin=bevel`、`stroke-linecap=square`）；flat：同幾何轉成填色多邊形（整數像素）

## flat profile（PixiJS 8.6.6 `GraphicsContext.svg()`）

讀 Pixi 原始碼（`scene/graphics/shared/svg/SVGParser`）確認的限制與對策：

| Pixi 行為 | flat 對策 |
|---|---|
| `<polygon>`／`<polyline>` 的 points 用 `/\d+/g` 解析 —— 小數與負號被拆開 | 一律輸出 `<path>` |
| 有 `style` 就忽略 `fill`／`stroke` 屬性；子元素關不掉繼承的填色 | 每個圖元自帶完整 style（含 `fill:none`）、不輸出 `<g>` |
| 不支援漸層（`url(#…)` 直接丟錯）、裁切、transform、`<text>` | 漸層取平均色、略過被裁切的花紋、仿射矩陣烘焙進座標 |
| 不讀 `stroke-linecap`／`stroke-linejoin`／`stroke-dasharray` | 字改多邊形；虛線略過 |
| 可旋轉的橢圓不支援 | 轉 4 段貝茲 path |
| 放射漸層的光暈 | 疊 6 層同心形狀近似淡出（有階梯感，比整片實心圓好）；縱向漸層仍取平均色 |
| 挖洞路徑（外框） | 框類拆成四條邊各自填色 |

驗證：`verify_svg` 的 `checkFlat`（靜態規則）＋ `pixi_check.mjs`（Pixi 與瀏覽器各畫一次，遮罩擴 1 px 互相涵蓋率 ≥ 0.95）。

## 新增 kind 的步驟

1. `gamekit.mjs` 的 `KINDS` 加 `{ category, build(spec, theme) → { w, h, L?, parts, alias, anchor? } }` —— 顏色一律取自 theme token
2. `SAMPLES` 加涵蓋所有選項的樣本（沒有樣本＝verify 紅）
3. 動畫 kind：`anim: { frames, loop? }`，`build(spec, theme, t)` 只用相位 t；循環的 t＝1 必須回到 t＝0（旋轉零件轉到對稱角；🔴 不要先壓扁再旋轉）。
   接縫檢查一律比 **flat**（座標已烘焙）：texture 的旋轉藏在 `transform` 屬性裡，數字比對會兩頭錯（壓扁光看不出跳、對稱框卻被當成跳）
4. `node verify_svg.mjs`、`ARK_SVGA_PIXI=… node pixi_check.mjs`、`node --test tests/*.test.mjs` 全綠；`gamekit.mjs preview` 目視
5. 造型改變升 minor
