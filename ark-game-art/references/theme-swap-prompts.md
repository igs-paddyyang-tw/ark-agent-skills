# theme-swap-prompts.md — 老虎機／魚機「換美術主題」提詞全集（1.6.0）

> 來源：2026-12-16～17 捕魚宙斯、捕魚金兔整台換新（Paddy 用 ChatGPT 等影像模型產圖，kiro-bot 切圖接進遊戲）。
> 實際用過的全文在 `examples/prompts/fishslot-zeus.txt`、`fishslot-rabbit.txt`。本頁是通用模板：`{theme}`＝主題（例：Lunar New Year golden rabbit）、`{motif}`＝主題元素（例：red lanterns, auspicious clouds, jade rabbit）、`{palette}`＝配色。
> 成果圖：`examples/gallery/theme-swap.jpg`（金兔細框、Bonus、輕量版命中，宙斯命中新舊對照）。

## 共同規則（每段提詞都要有）

- **一定附參考圖**：一張圖分兩區，①畫風（已定案的新版素材 3～5 個）、②造型（要改的原圖，標 A、B、C…）。提詞寫「same style as part ①」「use part ② only for shapes」。
- **純綠底 `#00FF00`、主體不用綠**、每個物件分開留空、不重疊、不要陰影；只有背景圖是整張、不用綠底。
- **數字和文字一律由程式寫**：押注、幣值、局數、贏分都不畫。底板、幣面、面板中間留白，提詞要寫「EMPTY」「no numbers」。
- **框類上緣留給標題**：上緣不放冠飾（會被標題擋住），裝飾只放兩側。
- **特效中間要鏤空**：命中／爆炸只留細環和火花，不畫實心圓盤。實心圖就算半透明，疊多了還是會擋住魚。
- 依序排、一張只放一類，切圖才對得上 `order`。

## 一台要出的圖（11 張）

| 代號 | 內容 | 切法（本 skill／專案腳本） |
|---|---|---|
| A | 符號 12～13 個（WILD、SCATTER、高分、字母） | `art_split`（`--join` 把字母上的小鑽石併回） |
| N | 老虎機背景（整張） | 不去背、置中裁比例 |
| O | 轉輪框（細框、中間綠） | 去背後量中間透明窗，盤面對齊窗 |
| P | 標題字 | 去背 |
| Q | 魚場背景（直式整張） | 不去背 |
| C | 砲台 1～5 級＋子彈 | 格子切或 `art_split` |
| D | 操作列（按鈕底板、按下狀態、圖示） | `art_split` |
| E | 收集條＋幣格＋銅銀金彩虹幣 | `art_split`；條用九宮格拉長 |
| H | 子彈命中與 ×10 爆炸序列（3 列 × 6 格） | **整格切、不裁到主體**（中心才對得齊） |
| F | Bonus 盤：格子三態、空白幣、特殊符號、盤底板 | `art_split` |
| G | Bonus 演出字（BUY BONUS!／FREE GAMES／BIG·MEGA·SUPER WIN／+SPINS／TOTAL WIN）＋兩種面板 | `art_split` |

## 模板

### A 符號
```
A slot machine symbol sheet for a {theme} slot game, on a flat pure green background (#00FF00).
Use the attached image: part ① is the STYLE reference ({style words}); part ② shows the SHAPE references A–M (keep each symbol's subject and plate shape, redraw in the ① style with {palette}).
Grid 4 columns, in order: A "WILD" badge …, B scatter …, C～G high symbols …, H "A", I "K", J "Q", K "J", L "10", M "9" chunky glossy letters with a small gem on top.
Every symbol square, same size, centered, separated by clear empty space, no overlap, no shadow, no extra text except WILD / letters / numbers. Each symbol at least 300 px.
```

### O 轉輪框（細框）
```
A cute cartoon golden slot reel frame for a {theme} theme, wide rectangle 1384x1024.
Make the border THIN and elegant: a slim glossy gold frame only about 40 px wide, with a fine inner line and tiny {motif} at the four corners.
NO crest, gem or decoration on the top edge (the game title is placed there) and nothing sticking out above the frame; side decorations only on the left and right.
The inside of the frame must be EMPTY and filled with flat pure green (#00FF00), the outside also flat pure green. Straight clean inner edge, no shadow, no symbols, no text.
```

### N／Q 背景
```
A cute cartoon background for the top slot area of a {theme} game, 1440x1024 landscape: {scene}, soft shading, same style as part ①. No characters in front, no text, no UI.
A cute cartoon underwater background for a fishing game, portrait 720x1280: {ocean scene with motif}, calm and not too busy (fish swim on top). No fish, no characters, no text, no UI.
```

### P 標題字
```
The game title text "{TITLE}" in the same style as the reference title: chunky rounded glossy gold letters with thick dark outline, plus {motif accents}, on a flat pure green background (#00FF00), no other text.
```

### C／D／E 砲台與 UI
```
A sprite sheet of fishing-game cannon turrets and projectiles: keep the same layout and level progression as the attached set (5 turrets in the top row, level 1 to 5 getting bigger and fancier; 5 matching projectiles in the bottom row), redesigned in a {theme} theme ({palette}, {motif}). Turrets top-down, barrels pointing straight UP; projectiles pointing UP with a glowing tail.
A game UI kit …: 1. a wide rounded button plate (empty) 2. a square plate (empty) 3./4. the same plates glowing/pressed 5. minus 6. plus 7. crosshair target icons.
A game UI kit …: 1. a long horizontal bar panel (empty capsule, about 7:1) 2. an empty round coin slot 3. bronze, silver, gold {theme} coins 4. a rainbow coin 5. a small coin icon.
Flat pure green background (#00FF00), no text, no shadow, each item separated by clear empty space, large size.
```

### H 命中與 ×10 爆炸（輕量版）
```
A 3-row x 6-column sprite sheet of LIGHTWEIGHT hit effects for a cute chibi {theme} fishing arcade game, top-down view, each cell square and evenly spaced, effect centered, solid pure green #00FF00 background, no green in the effect, no text, no grid lines.
IMPORTANT: the CENTER of every effect must be EMPTY / see-through (only thin outer rings and sparks), thin strokes, small soft glow, no filled discs or solid shapes, so the fish behind stay visible.
Row 1: a thin {motif} ring that pops open and fades in 6 frames. Row 2: same, a bit bigger with extra sparks. Row 3 (x10): a quick flash in frame 1 only, then an expanding thin shockwave ring with small {motif} pieces flying outward, fading to nothing.
```

### F／G Bonus
```
A game UI sprite sheet for the bonus board of a {theme} slot, same style as the attached image. Items, each separated by clear empty space, large size:
1. an empty board cell (flat wide plate about 3:1) 2. the same cell LOCKED (dimmed, small padlock) 3. the same cell HIGHLIGHTED (glowing edge) 4. a round coin with an EMPTY plain center (a number will be written on it) 5～7. special symbols (cross / up arrow / mystery) as round charms 8. a large board background panel.
A game UI sprite sheet of bonus title texts and panels, same style as the attached title: 1. "BUY BONUS!" 2. "FREE GAMES" 3. "BIG WIN" 4. "MEGA WIN" 5. "SUPER WIN" (biggest) 6. "+SPINS" 7. "TOTAL WIN" 8. a wide capsule panel about 10:1, EMPTY inside 9. a result panel about 4:3, EMPTY inside.
Flat pure green background (#00FF00), no shadow, no numbers, no other text.
```

## 產回來之後（踩過的坑）

| 現象 | 原因 | 處理 |
|---|---|---|
| 金色、紅色光暈切出來偏橄欖綠 | 暖色光暈和綠底混色了，只降綠會留下黃綠色 | 色差還原（綠比紅藍多出的量當成底色佔比，減回去後改成透明度；光暈偏綠時加大 gain） |
| 淡出幀發綠、還原不回來 | AI 把淡出畫成和綠底混色 | 改拿最後一張清楚的幀放大並調低透明度，合成淡出幀 |
| 最後一格去背報「沒有主體」 | 淡到全透明 | 當成空幀 |
| 綠色主體（綠色 J）被洗白 | 對實心綠也做了去溢色 | 預設只處理半透明邊；強力去溢色只給沒有綠色主體的圖 |
| 框上緣的寶石被標題擋住 | 提詞沒寫上緣留空 | 用細框提詞重出 |
| 圖上有字或數字 | 提詞沒寫 EMPTY／no numbers | 重出 |
| 附言和畫面主題不一致 | 上傳時標錯 | 以畫面內容為準，並在回覆裡說明判斷依據 |
