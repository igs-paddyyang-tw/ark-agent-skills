# q-sheet-workflow.md — AI 素材表（很多角色一張圖）→ 每隻一份圖集（1.3.0）

> 12-16 實作：Paddy 提供的 Q 版魚種表（112 隻，16 系列 × 6～7 色）→ 112 份 PixiJS 圖集（swim／hit／death），QA 112／112 pass、PixiJS v8 解析 112／112。
> 範例素材：`examples/material/qfish-sheet-green.jpg`（Paddy 提供，AI 產圖，僅供本 skill 範例）；成果縮圖：`examples/gallery/qfish-112.png`。

## 什麼時候用

手上有一張「圖鑑表／素材表」：很多角色排在一起、每個角色一張靜態圖。要每個角色都能在 PixiJS 裡動。

| 你手上的表 | 走 |
|---|---|
| 背景是漸層、海底、泡泡、珊瑚 | **先重出純綠底**（提詞見 `prompts.md` P-1），本 skill 不做複雜背景去背 |
| 純色底，格線整齊 | `art_slice.py --grid CxR` |
| 純色底，排得不整齊或同列靠很近 | **`art_split.py`（依輪廓切）** |

## 三步

```bash
GA=.kiro/skills/ark-game-art
# ① 依輪廓切出每一隻（左右兩大塊的表給 --split-x 分界）
python3 $GA/scripts/art_split.py qfish-sheet-green.png --out cells --key '#00FF00' --split-x 660
#   ✅ 切出 112 個角色（面板1：6/6/6/6/6/6/6/7/6/7；面板2：6/6/6/6/6/5/5/5/5）
# ② 每一隻做狀態（游動＋受擊＋死亡），一隻一份圖集
for f in cells/q_*.png; do n=$(basename $f .png)
  python3 $GA/scripts/art_run.py $f --run runs/$n --name $n --states swim,hit,dying,death --recipes $GA/recipes/fish.json
done
# ③（選用）真的 PixiJS 驗
python3 $GA/scripts/art_pixi_check.py runs/q_p1r01c1/atlas --pixi node_modules/pixi.js/dist/pixi.min.js
```

`recipes/fish.json` 1.3.0 起含 `swim`（左右搖擺、上下浮動 8 格循環）、`hit`、`death`；1.4.0 加 `dying`（瀕死循環：低血量時播，死亡再切 `death`）。
檔名＝面板＋列＋欄（`q_p2r05c2`＝右半第 5 列第 2 隻）；要正式名稱就照 `split.json` 對照表改名。

## 判準（踩過的坑）

1. **漸層海底不能直接去背**：藍白色的魚會被一起挖掉——請素材提供者重出純綠底，不要硬調門檻。
2. **綠色角色可以用綠幕**：綠海龜、綠蟹的綠和 `#00FF00` 差很多，chroma key 會保住（實測完整）。
3. **投影切格不適合這種表**：`art_slice` 自動切只切出 24 格（同一列黏在一起）；`art_split` 依輪廓切出 112 隻。
4. **JPG 來源會留綠邊**（龍蝦觸鬚）：正式素材請給 PNG。
5. **觸鬚、泡泡斷開**：`--join N` 先擴張 N px 再連通，把斷開的部件併回本體；但會把靠很近的相鄰角色黏在一起（本例 `--join 2` 112 → 111、`--join 3` → 107）。預設 0，切完看數量對不對再決定。
