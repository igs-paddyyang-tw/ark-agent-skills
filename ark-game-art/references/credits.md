# credits.md — 參考來源與授權

| 來源 | 授權 | 本 skill 用了什麼 |
|---|---|---|
| [aldegad/sprite-gen](https://github.com/aldegad/sprite-gen) | Apache-2.0 | **流程觀念**（公開 README 與 docs，檢視版本 42a5a49，2026-12-05）：一次只產一個狀態列、以立繪鎖身分、依主體顏色選 chroma key、邊緣解混色成部分 alpha 而非直接砍、失敗即擋不產半套、manifest 記絕對矩形與各狀態 fps／loop、看動態 GIF 驗收 |
| PixiJS v8 `Spritesheet`／`AnimatedSprite` | MIT | 圖集 JSON 欄位（frames／animations／meta、trimmed、spriteSourceSize、anchor）依官方格式 |
| TexturePacker JSON hash | 格式慣例 | 圖集 JSON 形狀 |

**未複製 sprite-gen 的任何程式碼**；`scripts/` 全部為 Ark 原創實作（Pillow＋NumPy，scipy 可選）。
sprite-gen 另有本 skill 沒做的能力（影片→循環、像素格還原、策展網頁、引擎匯出、場景合成）；需要時直接用該專案，注意它的影片與部分產圖路徑要付費供應商。

範例角色「橘丸」由 `examples/make_sample.py` 以程式繪製，Ark 原創，可自由使用。
