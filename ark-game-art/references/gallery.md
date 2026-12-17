# gallery.md — 範例成果（自創圖，可當參考）

全部是 12-16 用本 skill 實作的成果縮圖；素材除特別標註外皆為 Ark 原創（ark-svg-animation 程式繪製）。

| 檔案 | 內容 | 怎麼做的 |
|---|---|---|
| `examples/gallery/totems-9.png` | 9 個 slot 圖騰（元寶、燈籠、爆竹、銅錢、橘子、WILD、SCATTER、銀元寶、銀錢）中獎動作的一格 | `from-vector.md`：`export_png` → `art_run --recipes recipes/slot-symbol.json --variant silver:hue=0:sat=0.08` |
| `examples/gallery/fish-original-19.png` | 19 種原創魚（參考魚機分級：小魚、中魚、大魚、功能蟹、Boss），每列：游動 2 格、受擊 2 格、死亡 3 格 | `from-vector.md` 魚種章節：`export_png --creature --strip` → `art_run --states swim:4 --derive hit,death` |
| `examples/gallery/fish-states.gif` | 鯊魚、炸彈蟹、火龍：一份圖集三個動作（游動｜受擊｜死亡） | 同上（1.2.0 `--derive` 合成） |
| `examples/gallery/creature-states.png` | `recipes/fish.json` 全部 21 個狀態（每列一個，1.5.0），同一隻 Q 版小丑魚 | `creature-actions.md`：`art_run --states <21 個> --recipes recipes/fish.json` |
| `examples/gallery/qfish-112.png` | 112 隻 Q 版魚游動的一格 | `q-sheet-workflow.md`：`art_split` → `art_run --states swim,hit,death`；素材 `examples/material/qfish-sheet-green.jpg`（Paddy 提供，AI 產圖） |

| `examples/gallery/fish-anime-60.jpg` | 60 隻魚種換成日本動漫風（一般魚、中大魚、功能蟹與吉祥物、Boss），每隻游動的一格；切格 60／60、QA 60／60 pass | `prompts.md` P-6：依現有造型畫純綠底參考圖 → Paddy 用 AI 產 4 張表（12-17）→ `art_split`＋`--reach 16` 重切 → `art_run`；提詞全文 `examples/prompts/fish-anime-60.txt` |
| `examples/gallery/theme-swap.jpg` | 捕魚金兔整台換新（細框、Bonus 開場／40 格盤／MEGA WIN 結算）、命中特效輕量版新舊對照（左宙斯、右金兔，各 8 發＋1 發 ×10） | `theme-swap-prompts.md`：Paddy 用 AI 產綠底圖（12-16～17）→ 切圖接進遊戲；提詞全文 `examples/prompts/` |

驗收數字（當時）：圖騰 9／9、原創魚 38／38、Q 版魚 112／112 QA pass；PixiJS v8 解析全部通過。
