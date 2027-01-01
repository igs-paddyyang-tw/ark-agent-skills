# 圖檔軌：連續圖 → 向量逐格動畫（`trace.mjs`）

## 什麼時候用

使用者手上有一張角色連續圖（分鏡圖、sprite sheet），要變成向量動畫或遊戲素材。
沒有圖、只有描述 → 用產生器（`creature`／`asset`）。要像素風 → `ark-pixel-animation`。

只處理使用者自己擁有的圖。來源是既有遊戲、動畫、品牌的角色時不處理，說明一次並改用產生器做原創造型。

## 一行跑完

```bash
S=.kiro/skills/ark-svg-animation/scripts
node $S/trace.mjs --image storyboard.png --out out/ --name cat --sheet
node $S/trace.mjs --check out/
```

不要為了格數、色數停下來問：先用預設值產出，看 `preview.html` 再調。使用者說了格數就帶 `--cols --rows`。

| 參數 | 預設 | 何時改 |
|---|---|---|
| `--cols --rows` | 自動偵測 | 偵測錯，或使用者已指定 |
| `--matte` | `auto` | `key`＝去掉與邊緣相連的背景色（純色或透明底）；`none`＝保留整格（場景）。auto：格子外圈大多是背景色 → key，否則 none |
| `--detail` | 240 | 描邊前的工作解析度（格子長邊像素）。檔案太大降到 160–200；要更多細節 320 |
| `--colors` | 去背 16／場景 32 | 色塊太碎就降，小特徵顏色不見就升（上限 64）|
| `--smooth` | 0.8 | 輪廓化簡容許誤差（工作像素）。越大越圓滑、檔案越小 |
| `--erase x,y,w,h` | 無 | 抹掉每格固定位置的標記（格號），格寬高的比例，例 `0,0,0.2,0.14` |
| `--order` | 原順序 | 重排或重複，例 `1,2,3,4,3,2`（來回播放）|
| `--fps` | 8 | 寫進 manifest 與動畫 SVG |
| `--inset` | 0.03 | 每格四邊內縮比例（切掉格線）|
| `--tol` | 36 | 背景色容許差。背景沒去乾淨加大，角色淺色部位被去掉就縮小 |
| `--sheet [--scale 2]` | 不出 | 另出 `<name>.png`＋`<name>.json`（PixiJS），需要 resvg 或 headless Chromium |

輸入：8-bit RGB(A) PNG 直接解碼（零相依）；其他格式（JPG、WebP、調色盤 PNG）經 headless Chromium 轉一次。

## 產物

| 檔案 | 用途 |
|---|---|
| `<name>/loop_<i>.svg` | 逐格 SVG，只有 `<path>`；每格 viewBox 相同 |
| `anim.svg` | 單檔動畫（SMIL 逐格切換），預覽與嵌網頁用 |
| `storyboard.svg` | 全部影格並排 |
| `preview.html` | 單檔預覽 |
| `manifest.json` | `source: 'trace'`、`version`、`viewBox`、`anchor`、`fps`、`grid`、`matte`、`palette`、`bytes`、`seam`、`warnings`、`files` |
| `<name>.png`＋`<name>.json` | `--sheet`：TexturePacker hash 格式，`animations.loop`、每格帶 `anchor` |

`anchor`：去背＝腳底中心（各格以腳底中心對齊）；場景＝畫面中心。

## 函式庫

```js
import { traceStoryboard, animSvg } from './trace.mjs';
const { frames, meta } = traceStoryboard({ w, h, data /* RGBA */ }, { name: 'cat', fps: 8, erase: '0,0,0.2,0.14' });
frames.loop;            // SVG 字串陣列，介面與 creature() 的 frames.swim 相同
```

瀏覽器內可直接把 `canvas.getImageData()` 的結果傳進去。

## 做法

1. 格數：純色底看每條切線附近有沒有空白間隔；場景底找整條同色的細分隔線。兩者取格數較多者。
2. 逐格內縮、抹標記、面積平均縮到工作解析度。
3. 去背（`key`）：從邊緣往內填掉背景色，角色內部的同色區保留；遠小於主體的雜物丟掉。
4. 色盤：全部影格共用。先分箱，再逐一挑「離已選顏色最遠 × 出現次數」的顏色，小面積的醒目色不會被擠掉。
5. 每個像素歸到最近的色，3×3 多數決一次，小碎塊併入鄰色。
6. 描邊：顏色依面積由大到小畫；每一色只描自己的區域，但向之後才畫的顏色擴張 2 px 墊在下面，所以相鄰色塊各自化簡後也不露縫。
7. 輪廓化簡後轉成路徑：尖角與貼邊的點保留直線轉折，其餘用二次曲線。

同一張圖＋同參數 → 逐位元組相同。

## 驗收

1. `trace.mjs --check out/`：安全（無 script、事件屬性、外部參照、文字）、結構、每格 viewBox 一致、非空白、單格體積（預設 128 KB，`--max-kb` 可改）。
2. 看 `manifest.json` 的 `grid`（自動偵測時要核對）與 `warnings`。
3. **打開 `preview.html` 或把 `storyboard.svg` 截圖來看**：格數對不對、有沒有殘留格線或文字、五官顏色還在不在。

| 現象 | 對策 |
|---|---|
| 格數偵測錯 | 帶 `--cols --rows` |
| 殘留格線 | 加大 `--inset` |
| 每格角落有格號 | `--erase` |
| 檔案太大 | 降 `--detail`、降 `--colors`、加大 `--smooth` |
| 小特徵（眼睛顏色）不見 | 升 `--detail` 或 `--colors` |
| 接縫警告 | 最後一格接不回第一格：用 `--order` 做來回播放，或接受它是一次性動作 |
| 有場景背景但只想要角色 | 這支不做場景去背。請使用者提供純色底或透明底的圖 |

## 限制（要照實告訴使用者）

- **描邊會改變畫面**：結果是色塊化的向量圖，不是原圖。漸層、毛髮紋理、細線會被簡化。要「原圖完全不變」就不要描邊，直接把原圖影格做成 sprite sheet。
- **體積**：插畫風場景每格約 40–110 KB，遠大於產生器的生物（單格 ≤ 4 KB）。遊戲內請用 `--sheet` 的貼圖；逐格 SVG 留給需要向量編輯或任意放大的場合。
- **只有 texture 用法**：路徑用 `fill-rule="evenodd"` 表示洞，沒有 `flat` profile，不保證 PixiJS `Graphics.svg()` 直接解析結果一致。
- **不屬於原創產生器**：不進物種登錄表，`verify_svg.mjs` 的確定性與預算檢查不涵蓋它；它有自己的 `--check` 與 `TRACE_VERSION`。
