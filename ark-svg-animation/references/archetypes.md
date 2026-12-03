# 14 種體型（rig）

座標慣例：頭在 y=0、尾在 y=1、中線 x=0、身長＝1；動畫只用相位 t（0～1，t＝i/n），所有曲線以 2π 為週期（`verify_svg` 驗等速與週期）。
每支 rig 匯出：`defaults`、可選 `individual(rnd)`（個體差，只在 resolve 抽一次）、`body(p)`、`extent(p)`（含動畫外擴，所有格共用 viewBox）、`parts(t, p, c)`。

| 體型 | 主要參數 | 動畫曲線 |
|---|---|---|
| `fusiform` | `bodyW` `bodyLen` `tailW` `swing`（度） `fin` `stripes` `eye` | 尾鰭繞尾柄旋轉 `sin(2πt)·swing`°、胸鰭相位差 π/2；貝茲身形、花紋裁切在身體內 |
| `shark` | `bodyW` `sway` `fin` `tail` `snout` | 中線偏移 `sin(2πt)·sway·y²`（頭穩尾擺） |
| `crab` | `shellW` `shellH` `leg` `claw` `open` `accessory` | 步足三腳步態（相位差 π）、螯開合；轉輪一循環轉 60°（3 輻對稱） |
| `ray` | `wing` `flap` `tail` | 翼尖 y `0.42＋sin·flap`、x 微縮 |
| `flat` | `rx` `ry` `fringe` | 緣鰭半徑 `1＋k(1.2＋sin(3θ−2πt))`（行進波） |
| `puffer` | `r` `pulse` `spike` | 半徑 `r(1＋sin·pulse)`，刺跟著縮放 |
| `lobster` | `w` `sway` `ant` | 腹節 `sin(2πt−3y)·sway·y`、尾扇開合、觸角擺 |
| `cephalopod` | `head` `arm` `wave` | 8 觸手 `sin(2πt＋0.8i−0.9j)`（依序錯開＝行進波） |
| `jelly` | `bell` `len` `arc` | 傘體寬窄 `±12%`、觸手擺；`arc` 電弧亮度 `sin²` |
| `turtle` | `rx` `ry` `flip` | 前鰭角 `−0.5＋0.45 sin`、後鰭反相 |
| `snail` | `shell` `foot` | 腹足寬 `1＋0.08 sin`、觸角擺；殼固定 |
| `serpent` | `r` `amp` | 節鏈 `sin(2πt−5y)·amp·min(1,1.6y)`（Spine 部件魚的替代） |
| `token` | `r` `kind`（bison／monkey／wukong／cat） `bob` | 上下浮動 `sin·bob`、耳／角小擺 |
| `humanoid`（1.1.0） | 外觀表 look（見下節） | walk：步伐 `−cos 2πt`、起伏 `(1−cos 4πt)/2`、手臂 `sin 2πt`／`sin 2π(t+¼)`；dead 2 格 |

被捕（catch，所有體型共用）：3 格關鍵值〔閃白 0.6→0.25→0.1、旋轉 0→12°→−6°、縮放 1→1.05→0.8、透明度 1→1→0.4〕，格數不同時內插。
變體：`twister`（虛線旋風外圈）、`gold`（金色系）、`boss`（淡外圈）。

## 圖元（rig 可用）

`ellipse`、`circle`、`polygon`、`polyline`、`path`（`d`：`['M',x,y]`／`['L',…]`／`['Q',…]`／`['C',…]`／`['Z']`）、
`eye`（`cx cy r` → 眼白＋瞳孔＋反光）、`clip`（`shape`＋`children`：子圖元只畫在 shape 內）、`g`（`rot` 繞 `ox oy` 旋轉；給了 `rot` 就一律輸出，含 0°，各格結構才一致）。
填色：顏色字串，或 `'grad'`（身體放射漸層：亮→主→暗）、`'glow'`（亮色淡出到透明）。筆寬 `sw`、虛線 `dash` 皆為正規化單位。

## humanoid 側面人形（1.1.0）

與其他 13 支 rig 不同的地方：

| 項目 | 其他體型 | humanoid |
|---|---|---|
| 座標 | 身長＝1 正規化，`length` 決定像素 | 絕對單位：viewBox＝外觀表的像素格 `box` × `UNIT`（5），`length`／`facing` 不適用（一律朝右側面） |
| 狀態 | `swim`（循環）＋`catch`（被捕） | **`walk`**（循環，預設 4 格）＋**`dead`**（2 格：0 往後仰、1 倒地；整體一個 matrix 變換＋影子／血漬在變換外） |
| 組格 | `svg_anim.mjs` 的 `frame()` | `figure.mjs`（舊物種完全不經過 → 輸出逐位元組不變） |
| 瘦身 | 無 | `draw.mjs` `slimSvg`：描邊色／圓頭／最常見筆寬提到根、座標 ≥ 10 取整數、筆寬量化 0.5、`#aabbcc→#abc`；`figure.mjs` `mergeParts`：同色無描邊多邊形、同色同筆寬線條併成一條 path，polygon／polyline 改 path |
| profile | texture／flat | **只有 texture**（flat 丟錯，理由見下） |
| 錨點 | 身體中心 | 腳底（地面線 0.955）水平置中 |

### 型態

| 型態 | 怎麼選 | 畫法 |
|---|---|---|
| `walk` | 預設 | 卡通大頭、粗描邊、放射漸層；拖步、手前伸晃、身體起伏；體格 `build: fat／huge`、`child`、`hunch`（駝背）、`pose: 'run'`（擺臂） |
| `crawl` | look `pose: 'crawl'` 或 `form: 'crawl'` | 身體貼地、雙手輪流抓地、腳拖在後；dead＝頭栽地（前傾 14°）→ 翻成仰躺（`flipY`） |
| `boss` | look `form: 'boss'`／`cls: 'boss'`（登錄表 `params.form`） | 巨大屠夫：駝峰＋大肚、皮圍裙、鐵鉤、大剁刀沿橢圓揮動、背上武器殘骸；`stage` normal／rage（變紅、暴筋、黃眼）／fury（＋全身冒火、白熱眼）；倒地只留斷劍與斧頭 |

### 外觀表 look（全部選填，顏色一律 `#rrggbb`）

`skin` `shirt` `pants` `hair` `band`（頭帶） · 衣著 `stripe`（3 條寬紋）`stripes`（2 條）`camo` `vest` `tie` `collar` `apron` `armor` `belt` `backpack` `tank` `dress` ·
帽子 `hat: { kind: cap|helmet|visor|nurse, color, badge?, band? }` · 手持 `mop` `cane` `cleaver` · `mutant`（第三隻手＋背上增生） ·
特殊配件 `special: bomb|electric|drill|drill2|flash|flag|wheel` · 尺寸 `box: [w, h]` 或 `'small'…'boss'` · `seed`（造型個體差的種子，預設名字） ·
道具色 `ink: { outline, red, yellow, … }`（覆寫 `INK` 個別鍵） · 屍王 `skin` `rageSkin` `shade` `rageShade` `leather` `pants` `stage`

### 設計取捨：外觀表單一來源（不在技能裡抄表）

- **問題**：像素版產生器（aidev `zombiegen.js`）已有 25 種殭屍的外觀表（色盤索引）。技能若再存一份 `#hex` 外觀，兩邊各改各的就漂移，而且技能是跨專案的、不該背某款遊戲的外觀。
- **做法**：`species.mjs` 只登錄「名字 → `humanoid`＋`ref`（伺服器 type）」（屍王另登 `form`／`stage`，因為那是物種身分、不是外觀）；外觀在**呼叫時**由使用方帶 `looks`（`{ [ref]: look }`）。`looks.mjs` 的 `looksFromPixelTable()` 把像素版的表（`ZOMBIE_PAL`＋`ZOMBIES`＋`BOSS`＋`SIZES`）轉成 look：色盤索引 → 色碼、`cls` → `box`、布林／字串欄位原樣；道具色與屍王色取色盤固定索引（像素版色盤只往後加，索引不移位）。瀏覽器直接吃 `window.ZombieGen`，node 用 `loadPixelTable(file)`（vm 執行、不污染全域）。
- **守門**：測試驗「改外觀表的一個顏色 → SVG 跟著變」與「登錄表的 humanoid 不可有 `palette` 或 ref／form／stage 以外的參數」；`verify_svg --looks <表>` 驗每個 ref 都在表裡（`--strict` 下缺＝失敗）。
- **沒給表**：用中性預設外觀（灰膚灰衣）、`meta.look: 'default'` —— 畫面不空白、但一看就知道沒接表。
- **代價**：使用方必須能載入自己的外觀表（瀏覽器多一個 `<script>`；node 多一行 `loadPixelTable`）。換來的是一份表、兩種畫風（像素／向量）永遠一致。

### 設計取捨：不提供 flat（計畫 T3 決議：走「載入時轉貼圖」）

1. **衣服花樣靠裁切**：條紋、迷彩、背心、護甲、炸藥、頭帶都裁在身體輪廓內；PixiJS 8.6.6 `Graphics.svg()` 不支援裁切 —— flat 只能把花樣拿掉（外觀錯）或讓它溢出身體（更錯）。
2. **倒地是整體變換**：烘焙進座標可行，但花樣問題仍在。
3. **效能**：多人桌同時上百隻殭屍，每隻每格用 Graphics 重新三角化比貼圖貴；計畫 T4 本來就定「載入時依實際大小轉一次貼圖、線性縮放」。
4. **體積**：flat 每個圖元自帶完整 style，人形約 2 倍，一般殭屍會超過 8 KB。

所以 humanoid 傳 `profile: 'flat'` 會**丟錯**；`verify_svg` 另驗這件事（輸出缺花紋的圖算違規）。
`pixi_check` 只比 flat 輸出，人形不在它的範圍；texture 由遊戲載入時 `Texture.from(svg)`／離屏 canvas 轉貼圖。
