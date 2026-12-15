# ai-row-workflow.md — AI 狀態列：要「部件真的在動」的新姿勢時

衍生做不到走路邁步、揮劍、施法——那需要影像模型畫新姿勢。這條路只把**成功條件**固定下來，模型用你手上有的。

## 為什麼不能一句「畫 sprite sheet」

| 直接叫模型畫整張 sheet 會得到 | 這裡怎麼擋 |
|---|---|
| 每格臉、比例、配色不一樣 | 以去背立繪 `ref/base.png` 當參考圖＋提詞的 identity lock 段；QA-07 量各格面積抖動 |
| 背景去不掉（漸層、陰影、地板） | 提詞鎖「單一純色 key、無漸層無陰影」；key 由腳本量主體顏色後挑最遠的 |
| 姿勢重疊、不在格線上 | **一次只產一個狀態的一橫列**＋版面導引圖（等距格、地面線、第 1 格放立繪當比例尺） |
| 格數不對 | from-raw 自動切格數 ≠ 要求時改等分並警告；人看 contact.png 決定重產 |

## 步驟

```bash
python scripts/art_prompt.py hero.png --run runs/hero --name hero --states walk:6,attack:5,cast:4 --style "厚塗卡通，粗黑描邊"
# → 對每個狀態：把 ref/base.png ＋ guides/<state>.png 當參考圖、prompts/<state>.txt 當提詞，丟給影像模型
# → 產出存成 runs/hero/raw/<state>.png（一個狀態一張橫列圖）
python scripts/art_run.py --from-raw runs/hero       # 去背 → 切格 → 圖集 → QA；raw 沒齊就 exit 2
```

## key 怎麼選（`--key auto` 的邏輯）

量立繪每個像素到四個候選 key 的距離，取第 2 百分位（最靠近 key 的那 2% 像素有多近），挑最大的。
分數 < 90 會警告：沒有任何 key 夠安全，產圖後要特別看近 key 色部位。

| 主體主色 | 用 | 原因 |
|---|---|---|
| 橘、紅、粉、紫 | green | 洋紅與紅／粉同為高 R，邊緣混色會吃掉輪廓 |
| 綠、青綠、橄欖 | magenta | — |
| 同時有粉與綠 | auto 量；產後檢查兩者都還在 | 挑離「較大／較重要材質」遠的 |
| 藍 | green 或 magenta | 不要用 blue／cyan |

## 可用的影像模型

任何**能吃參考圖**的都行（要鎖身分一定要給參考圖）：agent 內建的影像工具、各家影像 API、本機 ComfyUI 等。
免費額度與授權條款各家不同、且常變動——商用前自行確認該模型輸出可否商用；本 skill 不綁定也不代管任何供應商金鑰。

## 產完看什麼（QA 過了還是要用眼睛）

1. `atlas/qa/<state>.gif`：動起來順不順、有沒有哪一格臉變了
2. `atlas/qa/contact.png` 右半（key 色底）：邊緣有沒有殘邊；左半（棋盤底）：有沒有被挖洞
3. QA-07 提醒哪一列大小不一 → 只重產那一列的 raw，再跑一次 `--from-raw`
4. 走路／跑步循環要特別看最後一格接回第一格；不順就多產一格或刪一格（改 art-request.json 的 frames 後重切）

## 常見修法

| 現象 | 修 |
|---|---|
| 邊緣一圈 key 色 | `art_cutout.py --t-hard` 加大（預設 70）或 `--reach` 加到 4–5 |
| 主體被吃掉一塊 | key 與主體太近：換 key 重產；或 `--t-hard` 調小 |
| 手臂與身體間留背景色 | 預設會清內洞；若被關掉拿掉 `--keep-holes` |
| 自動切格數不對 | 姿勢黏在一起：重產並在提詞強調 spacing；或 `art_slice.py --grid Nx1` |
