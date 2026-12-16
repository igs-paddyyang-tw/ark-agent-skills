# from-vector.md — 向量原創素材 → 多狀態圖騰（ark-svg-animation × ark-game-art，1.1.0）

> 12-16 實作 9 組老虎機圖騰後整理（元寶、燈籠、爆竹、銅錢、橘子、WILD、SCATTER＋銀元寶、銀錢；QA 全 pass、PixiJS v8 解析全過）。

## 什麼時候用

要一組**原創**老虎機符號（圖騰），每個都要待機、中獎、落下三種動作，還要稀有度配色。手上沒有美術圖、也不想用競品圖。

| 分工 | skill | 做什麼 |
|---|---|---|
| 畫圖 | ark-svg-animation | gamekit 原創符號 → **透明底 PNG**（`export_png.mjs`） |
| 動作與配色 | ark-game-art | 衍生狀態（`recipes/slot-symbol.json`）、換色、圖集、QA |
| 只要一種整體動作 | ark-svg-animation | `pixi_anim.mjs` 就夠，不必走本頁 |

## 一行一步

```bash
SV=.kiro/skills/ark-svg-animation/scripts; GA=.kiro/skills/ark-game-art
# ① 原創符號 → 透明底 PNG（批次清單：[{"name","kind","spec"}]；kind/spec 見 ark-svg-animation references/gamekit.md）
node $SV/export_png.mjs --batch totems.json --out-dir src/ --size 256
# ② 每個符號：待機／中獎／落下，再加銀色款
python3 $GA/scripts/art_run.py src/yuanbao.png --run runs/yuanbao --name yuanbao --size 192 \
  --states idle,win,land --recipes $GA/recipes/slot-symbol.json --variant silver:hue=0:sat=0.08
# ③（選用）真的 PixiJS 驗
python3 $GA/scripts/art_pixi_check.py runs/yuanbao/atlas --pixi node_modules/pixi.js/dist/pixi.min.js
```

`totems.json` 範例：

```json
[{"name":"yuanbao","kind":"icon","spec":{"name":"yuanbao"}},
 {"name":"wild","kind":"badge","spec":{"type":"wild"}}]
```

注意 `icon` 的參數叫 `name`、`badge` 叫 `type`；給錯會畫成預設圖（皇冠）而且不報錯——跑完先看 `atlas/qa/contact.png`。

## 配方 `recipes/slot-symbol.json`

| 狀態 | 格 | fps | 循環 | 用途 |
|---|---|---|---|---|
| idle | 8 | 8 | ✓ | 盤面上輕微呼吸 |
| win | 10 | 14 | | 中獎：放大 1.2 倍＋閃白＋左右搖擺，回到原尺寸 |
| land | 6 | 16 | | 停輪落下：從上方落入、擠壓回彈 |

要改手感直接複製一份改；格式見 `derive-recipes.md`。

## 判準（踩過的坑）

1. **向量來源一定輸出透明底**。畫在綠幕／洋紅底上，半透明陰影、光暈會被底色染到，去背去不乾淨（元寶陰影實測 QA-04 key 殘留 1.4%）。透明底進 `art_run` 會判定「已去背」原樣使用。
2. **QA 不過不要調門檻硬過**：先看 contact.png 右半 key 色底，殘留的是不是素材本身的半透明部分。
3. **換色只對有彩度的部分**：`sat=0.08` 做銀色款，黑線與白色高光不動；金色系做銅色用 `hue=-15:sat=0.8:val=0.85` 起手再看。
4. 圖集交付前 `art_pixi_check.py`；相對路徑 1.0.1 起可用。

## 魚種（1.2.0；12-16 參考海王魚機分級驗證 19 種原創魚）

| 分級（參考） | 本次用的原創物種（ark-svg-animation） |
|---|---|
| 小魚 | NEMO、BUTTERFLY、GURNARD、FLAT_FISH |
| 中魚 | PUFFER_FISH、LION_FISH、ANGLER_FISH、SEA_TURTLE、LOBSTER、OCTOPUS |
| 大魚 | SAIL_FISH、SHARK、MANTARAY、KILLER_WHALE |
| 功能蟹 | BOMB_CRAB、DRILL_CRAB、LASER_CRAB、WHEEL_CRAB |
| Boss | FIRE_DRAGON |

只參考「分級與定位」，不描任何現有遊戲的圖。

```bash
# ① 游動連續圖（透明底）：svg 的 swim 格橫排
node $SV/export_png.mjs --creature SHARK --length 240 --strip --out src/SHARK-strip.png
# ② 切格游動＋從第 1 格衍生受擊、死亡 → 一份圖集
python3 $GA/scripts/art_run.py src/SHARK-strip.png --run runs/SHARK --name SHARK --states swim:4 \
  --derive hit,death --recipes $GA/recipes/fish.json
```

判準：
1. **蟹類朝上出圖**（`export_png --creature` 對 `*_CRAB` 預設 `up`）；朝右時身體轉 90°，QA 不會擋，只有看 contact.png 才發現。
2. 名稱打錯 svg 會畫成預設魚形——`export_png --creature` 會回報「不在物種登錄表」並 exit 1。
3. 一隻魚一份圖集：游動用 svg 原本的身體擺動（切格），受擊、死亡用衍生；`--derive` 以 anchor 對齊合併，client 只要切 `animations.swim／hit／death`。
