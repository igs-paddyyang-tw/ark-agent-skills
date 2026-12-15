# 一張圖＋動作 → 像素 PixiJS 動畫（`pixel_anim.py`，1.4.0）

> 與 ark-svg-animation 1.6.0 `pixi_anim.mjs` 同一套流程與產物命名；差別是這裡全程整數像素、只用固定色盤、PixiJS 用 `nearest` 放大。

## 什麼時候用

要在 PixiJS 播像素風的**短循環動畫**（符號中獎、呼吸、跳動、金幣翻面），手上只有一張圖或什麼都沒有。全程免費。

| 需求 | 用什麼 |
|---|---|
| 一張圖做整體動作 | **本頁 `pixel_anim.py`** |
| 有連續圖（分鏡） | `storyboard_to_pixel.py` |
| 名字 → Q 版角色 sheet | `export_sheet.py` |
| 向量、可任意放大 | ark-svg-animation `pixi_anim.mjs` |

## 一行跑完

```bash
S=.kiro/skills/ark-pixel-animation/scripts
PIXI=node_modules/pixi.js/dist/pixi.min.js        # 有就給：示範頁離線可開、--check 用真的 PixiJS 驗（需 playwright）
python3 $S/pixel_anim.py --demo wild --motion win --out out/wild --pixi $PIXI
python3 $S/pixel_anim.py --check out/wild --pixi $PIXI
python3 $S/verify_pixel.py out/wild/preview.html   # 既有像素驗收（色盤、決定性、FPS）也適用
```

| 參數 | 預設 | 說明 |
|---|---|---|
| 來源 | 必填其一 | `--demo wild｜coin｜gem`（內建原創像素符號）、`--image 自己的.png`（透明底較好；縮到 `--height` 並量化成 `--colors` 色，不描形） |
| `--motion` | `win` | `win` 亮框閃爍＋繞圈星點＋上跳 1px／`pulse` 亮框粗細／`bounce` 整數跳動／`flip` 逐欄翻面 |
| `--frames` `--fps` | 8、10 | 像素節奏 8–12 fps |
| `--height` `--colors` | 32、16 | 只用在 `--image` |
| `--scale` | 6 | 示範頁整數放大倍率 |

`flip` 適合正反同圖的東西（金幣、寶石）；有字的符號翻到背面會是鏡像字。

## 產物

沿用 `sheet_export.export_all`：`frames/*.png`、`spritesheet.png＋.json`（邏輯像素、`meta.scaleMode: nearest`）、`anim.svg`、`storyboard.svg`、`preview.html`（`window.__pixel`）、`_contact_sheet.png`；另加：

| 檔案 | 用途 |
|---|---|
| `assetpack/<name>{tps}/` | 丟進 AssetPack 專案即自動打圖集（官方免費）；AssetPack 的圖集與本頁 `spritesheet.json` 二擇一 |
| `demo.html` | PixiJS v8 `AnimatedSprite` 示範（`TextureStyle.defaultOptions.scaleMode = 'nearest'`、整數倍放大；成功時標題列顯示「✅ N 格」） |
| `manifest.json` | 來源、動作、格數、色盤、自我檢查結果（含 `sheet_size`） |

## 在 PixiJS 專案裡播

```js
import { Assets, AnimatedSprite, TextureStyle } from 'pixi.js';
TextureStyle.defaultOptions.scaleMode = 'nearest';         // 像素一定要 nearest，否則放大會糊
const sheet = await Assets.load('spritesheet.json');
const anim = new AnimatedSprite(sheet.animations.sym_wild);
anim.animationSpeed = 10 / 60; anim.scale.set(6);          // 整數倍
anim.roundPixels = true; anim.play();
```

## 驗收

1. `--check out/<name> [--pixi pixi.min.js]`：圖集＝JSON、每邊 ≤ 4096、每格非空白、只用色盤色、相鄰格有變化、AssetPack 資料夾齊全、真的 PixiJS 讀得進。
2. `verify_pixel.py out/<name>/preview.html`。
3. **用 HTTP 開 `demo.html` 看**；無頭截圖帶 `--use-angle=swiftshader --enable-unsafe-swiftshader`、等真實時間（不要 `--virtual-time-budget`）。

| 現象 | 對策 |
|---|---|
| 示範頁符號是黑色方塊 | 圖集超過 GPU 上限（4096）→ 減格數；`--check` 與 `storyboard_to_pixel.py` 會警告 |
| 放大後糊 | `scaleMode` 沒設 `nearest`、或放大不是整數倍 |
| 色盤外顏色 | 動作只能用色盤色；外部工具改過 PNG 要重產 |
