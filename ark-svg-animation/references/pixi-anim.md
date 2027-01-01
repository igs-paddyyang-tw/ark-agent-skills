# PixiJS 免費自建動畫：一張圖 → 逐格 PNG → 圖集 → AnimatedSprite（`pixi_anim.mjs`，1.6.0）

## 什麼時候用

要在 PixiJS 播一段**短循環動畫**（老虎機符號中獎、按鈕呼吸、金幣翻面、道具跳動），手上只有一張圖、不想買 Spine。
全程免費：本 skill 產圖、resvg 轉圖（或 headless Chromium）、PixiJS 內建 `AnimatedSprite` 播放；要併進專案資產管線時用官方免費的 **AssetPack**。

| 需求 | 用什麼 |
|---|---|
| 一張圖做整體動作（縮放、跳、翻、發光） | **本頁 `pixi_anim.mjs`** |
| 魚、殭屍等生物的游動／被捕 | `sheet.mjs`（creature 逐格） |
| 手上有一張連續圖（分鏡） | `trace.mjs --sheet` |
| 部件各自動（手臂揮、尾巴擺） | 骨架動畫：免費選 DragonBones（官方停更，v8 只有社群移植）或 Rigby2D；付費選 Spine（官方有 PixiJS v8 runtime） |
| 一個符號要多種動作（待機／中獎／落下）、稀有度換色 | `export_png.mjs` 透明底 PNG → **ark-game-art**（`references/from-vector.md`） |
| 厚塗、3D 風格符號 | 點陣 PNG／WebP 圖集；來源給 `--png`，本頁只加整體動作、不改像素 |

## 一行跑完

```bash
S=.kiro/skills/ark-svg-animation/scripts
PIXI=node_modules/pixi.js/dist/pixi.min.js          # 有就給（示範頁離線可開、--check 用真的 PixiJS 驗）；沒有示範頁改用 CDN
node $S/pixi_anim.mjs --kind badge --spec '{"type":"wild"}' --motion win --out out/wild --pixi $PIXI
node $S/pixi_anim.mjs --check out/wild --pixi $PIXI
```

不要為了格數、fps 停下來問：先用預設跑，開 `demo.html` 看，再調。

| 參數 | 預設 | 說明 |
|---|---|---|
| 來源 | 必填其一 | `--kind <gamekit kind> --spec JSON`（原創，例 `badge`／`frame`／`royal`／`icon`）、`--svg 自己的.svg`、`--png 自己的.png`（透明底較好） |
| `--motion` | `win` | `win` 中獎（放大回彈＋放射光＋光暈）／`pulse` 呼吸／`bounce` 跳動／`flip` 翻面 |
| `--frames` | 12 | 一個循環幾格；最後一格接得回第一格 |
| `--fps` | 24 | 寫進 JSON 與示範頁（`animationSpeed = fps / 60`） |
| `--scale` | 2 | 輸出像素倍率（手機 dpr 2～3 不糊）；圖集超過 4096 會自動多列，單格超過就報錯要你降 |
| `--name` | 來源別名 | 圖集與檔名 |
| `--pixi` | 無 | 本機 `pixi.min.js`：複製到輸出旁邊、`--check` 時用它解析 |

## 產物

| 檔案 | 用途 |
|---|---|
| `<name>.png`＋`<name>.json` | **直接可用的圖集**（TexturePacker hash 格式，`animations.<motion>`，每邊 ≤ 4096） |
| `frames/<name>_NN.png` | 逐格 PNG（透明底），給美術調整或別的工具 |
| `assetpack/<name>{tps}/` | 同一批 PNG，整個資料夾丟進 AssetPack 專案的 `raw-assets/`，它會自動打圖集、出多解析度 |
| `demo.html` | PixiJS v8 `AnimatedSprite` 示範（點畫面暫停／播放；成功時標題列顯示「✅ N 格」） |
| `manifest.json` | 來源、動作、格數、尺寸、檔案清單 |

## 在 PixiJS 專案裡播

```js
import { Assets, AnimatedSprite } from 'pixi.js';
const sheet = await Assets.load('sym_wild.json');          // 圖集 json（png 同目錄）
const anim = new AnimatedSprite(sheet.animations.win);
anim.anchor.set(0.5);
anim.animationSpeed = 24 / 60;                              // fps ÷ 60
anim.loop = true; anim.play();
app.stage.addChild(anim);
```

- 中獎才播：平常用 `Sprite`（第 0 格），中獎換成 `AnimatedSprite.play()`，結束 `stop()`、`gotoAndStop(0)`。
- 換顯示尺寸用 `anim.scale`，不要重產；要更清楚才調 `--scale`。

## 用 AssetPack 管（可選，官方免費）

```bash
npm i -D @assetpack/core
# raw-assets/ 底下放 assetpack/<name>{tps}/ 整個資料夾；assetpack.config.mjs 用 pixiPipes()
npx assetpack
```

- 資料夾名稱帶 `{tps}` 就會被打成圖集；預設每張最大 4096、超過自動拆。
- AssetPack 會自己命名圖集與動畫（規則見其文件），和本頁直接產的 `<name>.json` 不同：一個專案二擇一，不要兩份都載。

## 驗收

1. `--check out/<name> --pixi <pixi.min.js>`：圖集 PNG＝JSON 尺寸、每邊 ≤ 4096、每格非空白、逐格 PNG 齊全且尺寸一致、相鄰格有變化、真的 PixiJS 讀得進 N 格。
2. **用 HTTP 開 `demo.html` 看動畫**（`python3 -m http.server`；`file://` 在部分瀏覽器讀不到 json）。標題列出現「✅ N 格」才算載入成功。
3. 無頭截圖要帶 `--use-angle=swiftshader --enable-unsafe-swiftshader`，等真實時間（`--timeout=5000`），不要用 `--virtual-time-budget`（圖片解碼會停在那裡）。

| 現象 | 原因／對策 |
|---|---|
| 示範頁符號是黑色方塊 | 圖集單邊超過 GPU 上限（常見 4096）→ 用 1.6.0 以後重產（自動多列）；`--check` 會紅 |
| 示範頁一直沒出現 | `file://` 開的或沒網路（CDN）→ 用 HTTP 開、給 `--pixi` |
| 動作太小看不出來 | 換 `win` 或加 `--frames`；`--check` 會擋「每一格都一樣」 |
| 手機上糊 | PixiJS `init` 要 `resolution: Math.min(devicePixelRatio, 3)`＋`autoDensity: true`（見 `slot-art-guide.md`）；或 `--scale 3` |

## 限制（照實告訴使用者）

- 本頁只做**整張圖**的動作；部件各自動要骨架動畫（見上表）。
- 點陣來源（`--png`）只是被移動、縮放、加光，不改像素、不描形；要向量化用 `trace.mjs`。
- 轉圖預設 resvg（不用系統字型）；改用 Chromium 時由該機器的瀏覽器版本繪製，換機器像素可能微差（JSON 與格數不變）。同一批素材不要混用兩個引擎。
