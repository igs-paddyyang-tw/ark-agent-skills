# ark-agent-skills Changelog

> 各專案同步 skills 時參考此檔案。格式：日期 + 動作 + 影響範圍。

---

## 2027-01-01 (ark-svg-animation 1.9.0 —— SVG 轉圖改用 resvg，Chromium 備援)

> Paddy 2027-01-01 #D3 選 1：SVG 轉圖改 resvg，量完再決定要不要 Rust。

- 新 `raster.mjs`：`export_png`／`sheet`／`pixi_anim`／`trace --sheet` 共用；resvg（wasm）優先，沒裝或內容需要瀏覽器時改用 Chromium；`ARK_SVGA_ENGINE=auto|resvg|chrome`
- 實測：5 個符號 719→171 ms、61 種圖集 9.4→2.6 秒；單張大圖集沒有變快（12 格 2 倍 750→1009 ms）
- 新 `raster_compare.mjs`：gamekit 全部樣本、61 物種、四種動作共 203 組與 Chromium 比對，沒有成片差異，只有 1 px 邊緣線
- 影響：指令與 JSON 不變；**裝了 resvg 之後重產的 PNG 邊緣像素會與舊圖略有不同**，同一批素材不要混用。沒裝 resvg 的環境行為與 1.8.0 相同

## 2026-12-31 (ark-game-art 1.8.0 —— 效能改寫，輸出像素不變)

> Paddy 12-31：依《ark-game-art 效能與 Rust／WASM 適用性分析》進行優化。先改 Python 結構，不引入 Rust。

- 衍生、換色只算看得到的像素；逐格最多 8 條執行緒；站間 PNG 改低壓縮；棋盤底快取
- 1024 立繪 34 格：全程 17.6→6.6 秒（衍生 5.8→0.55、換色 6.0→0.33）；剩下的時間主要在圖集與接觸表的 PNG 壓縮
- 六組素材（含半透明光暈、漸層、魚機 21 狀態）1,307 個產物新舊逐像素相同
- 影響：指令、`frames.json`、圖集位元組都不變；`frames/` 與 `assetpack/` 的 PNG 約大兩成

## 2026-12-29 (新增 ark-game-judge 1.2.0 —— 遊戲畫面評審團)

> Paddy 12-29：「對齊上游、建立標準、產出 ark-game-judge skill，補上 mini-game 和 bingo 的範例」。原作 guanwenwang（game-judge-panel 1.0.0），H5 小遊戲與賓果兩個專案各改過一版，收成一份。

- 三位 AI 評審（資淺玩家、資深玩家、美術顧問）各看各的；程式數人數、檢查逐字引文與有沒有漏；查證 → 修正計畫 → 一頁報告 → 新舊盲評
- 標準：`references/judge-standard.md`（十一個分數、怎麼排先後）、`references/prep-contract.md`（拍圖與量秒數的契約；前端節奏凍時鐘、伺服器節奏用正式速度）
- 範例：`examples/bingo`、`examples/mini-game` 各有開場範本（`panel.mjs new <資料夾> bingo`）、該拍什麼、該看什麼，和一份虛構的完整答案
- 相對 game-judge-panel 1.1.0：題目原文由 SKILL.md 移到 `references/question-bank.md`；報告樣式移到 `assets/`；加回歸測試 7 項
- 影響：裝過 `game-judge-panel` 的專案改裝這支、移除舊的；指令用法相同

## 2026-12-28 (ark-wiki-engine 3.4.0 —— 跨 domain 排序改看相關度)

> game-team 回報：`wiki_query` 搜共用範圍時，正確的頁常排第 3 或掉出前三。

- `wiki_query.py`：多 domain 改成同一批文件統一算 BM25，不再用櫃內名次融合；`--domains` 順序只決定同分先後。單一櫃輸出不變（5 櫃 120 次比對逐位相同）
- `wiki_context.py`：原本直接比各櫃自己的分數，同一個問題，改用同一支排序
- 對照（bigram，前三命中）：game-team H5 題 17→20／20、其他櫃 2→8／12、agent 用 all 範圍 8→28／32；另 6 個部署摘句找原頁 86→112／119，沒有任何一題變成找不到
- 新增 `scripts/tests/test_query_cross_domain.py`；多 domain 的 meta 現在也會帶 `hints`

## 2026-12-18 (ark-game-art 1.7.0、ark-superpowers 1.5.0 —— 產品負責人盤點與功能素材產圖包)

> Paddy 12-18：「把這次的 SOP 整理後更新回上游的 skill，讓下次可以照這個流程來產出」—— bingo-bot 社交賓果 MVP 補強＋V1 收集冊實作回貢。

- ark-game-art 1.7.0：新 `references/feature-art-kit-sop.md`（產品功能新素材產圖包：六步流程與出口條件、包格式 9 項契約、提詞規則、前端有圖用圖／沒圖程式畫、驗收）；腳本不變
- ark-superpowers 1.5.0：`references/modes/plan-workflow.md` 加「產品負責人模式」P-1～P-7（競品盤點 → 拍板單 → 分期 → 先估再規格 → 設計＋計畫 → 美術並行 → 追蹤驗收）
- 影響：純文件新增，消費端 `skills_sync.py update --apply` 即可

## 2026-12-17 (ark-game-art 1.6.1 —— 魚種表換畫風的提詞與踩坑)

> Paddy TG 12-17：「把這次的魚種的經驗提詞回到 skill……v1.6.1 增加更多提詞參考」—— fish-bot 60 隻魚種換日本動漫風（4 張 AI 表）實作回貢。

- `references/prompts.md` 加 P-6：現有魚種表換畫風（參考圖純綠無字版＋標註版、每張 12～16 隻、朝向、共用畫風段＋每格一句、一定要加的不透明句）；底色表加「暗綠角色照用綠底」「半透明／發光要靠提詞」兩列
- `references/q-sheet-workflow.md` 判準 6～11：半透明與發光透綠（QA 抓不到）、`art_split` 後回原圖 `art_cutout --reach 16` 重切（綠色殘留 9 隻 → 1 隻）、綠色殘留量法、`--join` 依表（魚 0／蟹 4／Boss 8）、Boss `--size 192`（256 時圖集超過 2048）、TG 照片壓縮
- 新 `examples/prompts/fish-anime-60.txt`（4 張表的提詞全文）、`examples/gallery/fish-anime-60.jpg`；`gallery.md` 加一列
- 只加文件與範例，腳本不變

## 2026-12-17 (ark-game-art 1.6.0 —— 換美術主題提詞全集)

> Paddy TG 12-17：「AI 提詞有放到 ark game art skill 當參考範例嗎」→ 捕魚宙斯、捕魚金兔整台換新用過的提詞收進 skill。

- 新 `references/theme-swap-prompts.md`：老虎機／魚機一台 11 張圖（符號、老虎機背景、細框、標題、魚場、砲台、操作列、收集條、命中與 ×10 爆炸序列、Bonus 盤、Bonus 演出字）的模板與切法對照；共同規則（數字由程式寫、框上緣留給標題、特效中間鏤空）；產回來的坑（暖色光暈色差還原、淡出幀合成、空幀、綠主體不強去溢色）
- 新 `examples/prompts/fishslot-zeus.txt`、`fishslot-rabbit.txt`（實際用過的全文）、`examples/gallery/theme-swap.jpg`；`prompts.md` 加 P-5、`gallery.md` 加一列
- 只加文件與範例，腳本不變

## 2026-12-17 (ark-game-art 1.5.0 —— 魚機生物動作全套)

> Paddy TG 12-17：「補魚拉霸魚種還需要哪些動作搭配不同生物」→ 選 3（全部配方＋AI 狀態列範例）。

- `recipes/fish.json` 4 → 21 個狀態：移動（turn 轉身、paddle 海龜、pulse 水母章魚、flap 魟魚、crab_walk 蟹橫走）、boss_hit、death_big（翻肚爆光）、共用 freeze／shock／burn、功能蟹 charge／trigger、Boss enter／attack／awaken／rage、史萊姆 split
- `art_derive` 新參數 `split`（兩份中心相距 split×身寬）；`art_prompt` 新生物動作 swim／crab_walk／pulse／flap／paddle（crab_walk 自動俯視提詞）
- 新 `references/creature-actions.md`（生物 × 動作、指令、client 切換規則）、`examples/expected/ai-row-creatures/`、`examples/gallery/creature-states.png`
- 驗證：21 狀態一份圖集 QA pass、Boss＋覺醒變體 QA pass；測試 T1～T10（T10 拿掉 split／俯視各自轉紅）

## 2026-12-17 (ark-game-art 1.4.0 —— 魚機配方加 dying 瀕死)

> Paddy TG 12-17：「有魚的遊動、被打和快死亡的動作嗎」→「幫我加一下和魚相關」。游動（swim）、被打（hit）1.2～1.3 已有，缺快死亡。

- `recipes/fish.json` 加 `dying`：8 格 6 fps 循環 —— 慢擺、往腹側歪（翻肚前兆）、紅光一明一暗、去飽和；client 低血量時播，死亡再切 `death`
- 驗證：Q 版魚 swim／hit／dying／death QA pass；測試 T8 改 `--derive hit,dying,death` 並檢查 dying 循環（已反證）

## 2026-12-16 (ark-game-art 1.3.0 —— 素材表依輪廓切＋SOP／提詞／範例圖收進 skill)

> Paddy TG 12-16：Q 版魚種表（重出純綠底）→ 112 隻；「這些 SOP、提詞和自創圖都整理到 skill 當參考」。

- 新 `scripts/art_split.py`：很多角色一張圖 → 依輪廓切成每隻一張透明 PNG＋`split.json`（面板／列／欄；`--split-x` 分面板、`--join` 併斷開部件）
- `recipes/fish.json` 加 `swim`（搖擺浮動 8 格循環）
- 新 references：`q-sheet-workflow.md`（112 隻實例與判準）、`prompts.md`（重出純綠底、Q 版魚種表、單一立繪、底色選擇）、`gallery.md`；新 `examples/gallery/`（圖騰、19 種原創魚、112 隻 Q 版魚縮圖與動圖）、`examples/material/qfish-sheet-green.jpg`（Paddy 提供，AI 產圖，僅供範例）
- 驗證：Q 版 112／112 QA pass、PixiJS 解析 112／112；測試 T1～T9（T9：交錯排列表 art_slice 只切 3 格、art_split 切 6 個）

## 2026-12-16 (ark-svg-animation 1.8.0、ark-game-art 1.2.0 —— 魚種：生物匯出＋切格衍生合成一份圖集)

> Paddy TG 12-16：參考海王魚機驗證 game-art 產各種魚種 → 選 3（配方＋判準入 skill、切格與衍生合成一份圖集）。

- ark-svg-animation 1.8.0：`export_png --creature`（立繪／`--strip` 游動連續圖；蟹類預設朝上；未登錄名稱 exit 1）
- ark-game-art 1.2.0：新 `art_merge.py`、`art_run --derive hit,death`（anchor 對齊合成一份圖集）、`recipes/fish.json`；`from-vector.md` 魚種章節
- 驗證：19 種原創魚（小魚／中魚／大魚／功能蟹／Boss）38／38 QA pass、PixiJS 8.6.6 解析 38／38；game-art T1～T8（T8 反證）、svg 98 passed／1 skipped（既有）
- 判準：蟹類朝右會轉 90° 且 QA 擋不到 → 一律朝上；名稱打錯會畫預設魚形 → 匯出時擋

## 2026-12-16 (ark-svg-animation 1.7.0、ark-game-art 1.1.0 —— 向量原創符號 → 多狀態圖騰 SOP)

> Paddy TG 12-16 選 1：把「svg 產素材 → game-art 做動作」寫成 SOP 加進兩個 skill。

- ark-svg-animation 1.7.0：新 `export_png.mjs`（gamekit → 透明底 PNG，`--batch`；守門：有 alpha、非空白、四邊留白）；`pixi-anim.md` 指路多狀態走 game-art
- ark-game-art 1.1.0：`art_run.py --recipes`（換色變體同配方重衍生）；新 `recipes/slot-symbol.json`（idle／win／land）、`references/from-vector.md`；測試 T7
- 判準：向量素材一律輸出透明底給 game-art（綠幕／洋紅底會把半透明陰影染色 → QA-04）；`icon` 參數叫 name、`badge` 叫 type，給錯會畫預設皇冠且不報錯
- 驗證：svg 97 passed／1 skipped（既有）、game-art T1～T7 通過（T7 反證：拿掉 --recipes 支援即紅）；端到端元寶三狀態＋銀色款 QA pass

## 2026-12-16 (ark-game-art 1.0.1 —— art_pixi_check 相對路徑崩潰修正)

- `art_pixi_check.py totems/wild/atlas` 這種相對路徑會在 `as_uri()` 丟 ValueError → 圖集與 pixi 路徑先 `resolve()`；用 9 組圖騰（相對路徑）實測通過

## 2026-12-16 (新 skill ark-game-art 1.0.0 —— 給素材、產新圖：去背／切格／衍生多狀態／換色／PixiJS 圖集／QA)

> Paddy TG 12-16 交付 zip、選 1 收進上游。

- 純色底立繪或連續圖 → 真 alpha 去背（解混色、despill）→ 切格或決定性衍生 idle／hurt／attack／jump／death／bob → 換色變體 → PixiJS v8 圖集（trim＋anchor）＋manifest＋AssetPack＋離線預覽 → QA-01～08；AI 狀態列只準備參考圖、導引圖、提詞
- 收錄前審查：不連網、不執行外部程式、刪檔限自己的 run 目錄；授權見 references/credits.md（參考 sprite-gen 流程觀念，未複製程式碼）
- AIPC 實測：T1～T6 通過、範例 still／sheet 兩路 QA pass、真的 PixiJS 8.6.6 解析通過（trim、anchor）；決定性說明改為「同環境逐位元組相同」（換 Pillow／NumPy 版本圖集與 expected 不同位元組，格數與 QA 相同）
- 分工：向量原創與單圖動作 → ark-svg-animation；像素風 → ark-pixel-animation；點陣素材去背、多狀態、換色 → ark-game-art

## 2026-12-16 (ark-pixel-animation 1.4.0 —— 對齊 svg 1.6.0：一張圖＋動作 → 像素 PixiJS 動畫)

> Paddy TG 12-16：「ark-pixel-animation 也優化，對齊 svg 優化好的部分，然後做範例」。

- 新 `scripts/pixel_anim.py`：`--demo wild｜coin｜gem`（內建原創像素符號；WILD 用 5 列像素字由程式產生）或 `--image`（縮放＋量化，不描形）；動作 `win`／`pulse`／`bounce`／`flip`（整數像素、只用色盤色）；產物沿用 `export_all`＋AssetPack `{tps}` 資料夾＋PixiJS v8 `AnimatedSprite` 示範頁（nearest）；`--check` 驗圖集＝JSON、每邊 ≤ 4096、色盤、非空白、有動、真的 PixiJS 解析（playwright）
- 新 `references/pixi-anim.md`；`references/pixijs.md` 補播 sprite sheet；`sheet_export.export_all` 回報 `sheet_size`，`storyboard_to_pixel.py` 超過 4096 會警告
- 實測：wild／coin／gem × 4 動作全過 `--check`＋PixiJS 8.6.6 解析＋`verify_pixel.py`；翻面原本取邊緣欄會變空白格，改取中心欄
- 測試 33 passed（新增 6；AIPC 補裝 playwright 後原本的環境失敗也過了）

## 2026-12-16 (ark-svg-animation 1.6.0 —— PixiJS 免費自建動畫：一張圖 → 逐格 PNG → 圖集 → AnimatedSprite)

> Paddy TG 12-16：「在 PixiJS 下免費自建動畫，產 PNG 再產動畫」選 1，示範做完整合進 skill 當 SOP 與 reference、腳本化。

- 新 `scripts/pixi_anim.mjs`：來源 gamekit（`--kind`）／自己的 SVG／自己的 PNG；動作 `win`／`pulse`／`bounce`／`flip`；產逐格 PNG、TexturePacker hash 圖集、AssetPack `{tps}` 資料夾、PixiJS v8 `AnimatedSprite` 示範頁；`--check` 驗圖集＝JSON、每邊 ≤ 4096、非空白、有動、真的 PixiJS 讀得進
- 新 `references/pixi-anim.md`：SOP、在專案裡播的程式片段、AssetPack 接法、驗收與排錯（黑方塊＝圖集超過 GPU 上限）
- 實測：WILD 符號 4 種動作各 12 格、PixiJS 8.6.6 播放截圖正常；一列排版 8396 px 會整張變黑 → 改多列（3496×2096）
- 既有物種與 gamekit 輸出逐位元組不變；skill 測試 95 passed、1 skipped（既有：缺 aidev zombiegen.js）

## 2026-12-10 (ark-pixel-animation 1.3.1、ark-pdf-tool 1.0.2 —— 沒裝 Pillow 也能 `--help`；上游測試改載 ark-skills-sync)

> Paddy TG 12-10 選 1。上游 `scripts/tests` 原本 29 failed＋8 errors：23＋8 是測試還在載 ark-skills-align 轉呼檔（`07edbf4` 已修），剩 6 支 `--help` 缺 Pillow 回 2。

- ark-pixel-animation 1.3.1：`export_sheet`／`verify_pixel`／`verify_sheet`／`storyboard_to_pixel` 缺件時遇 `-h／--help` 照樣印說明；其他情況仍 exit 2（已反證）；`sheet_export`（函式庫）缺件不再匯入即崩，單獨執行只印說明
- ark-pdf-tool 1.0.2：`create_validation_image.py` 的 Pillow 延後到函式內匯入
- 上游 `scripts/tests` 279 passed（無 Pillow 的環境）
- 影響：只動缺件時的 `--help` 行為，用法不變；消費端照常 `skills_sync.py update --apply`

---

## 2026-12-10 (ark-pixi-release 0.2.0 —— web.sources：App 殼打包多個 Vite 專案)

> Paddy TG 12-10 選 2：PADDY Game大廳 Android App（大廳＋9 款打進一個 App）V1 卡在「殼本身沒有 pixi／vite／vite.config」，Gate 只認單一遊戲目錄。

- 新設定 `web.sources`（相對 project.root；字串或 `{path, outputDir}`）：pixi.js／vite 解析版本與 vite.config 改成**逐一來源**檢查，訊息前綴［來源名］
  - 不用 PixiJS 的來源（大廳）記 INFO；但至少要有一個來源用 PixiJS，否則 BLOCK
  - 來源路徑沒有 package.json → CFG-013（exit 7）
  - Capacitor 版本、webDir、原生專案仍看 App 殼；沒設 `web.sources` 行為與 0.1 相同
- 測試 49 passed（+9）：殼不設 sources 必紅、殼＋sources 綠且確認逐一掃到、7 條來源規則壞樣本必紅
- 實跑 paddy-lobby（App 殼＋大廳＋9 款）：NOT READY（exit 2）只剩 AND-101 JDK／AND-102 Android SDK
- 影響：已裝 ark-pixi-release 的消費端 `skills_sync.py update --apply`；單一專案用法不變

---

## 2026-12-09 (ark-pixi-release 0.1.0 —— 新 skill：PixiJS 跨平台 Release Gate V1)

> Paddy TG 12-09：PixiJS 雙平台打包 Skill 規格（kiro-cli `docs/specs/pixi-cross-platform-release-spec.md` v0.3），選 1「先做 V1，拿單人殭屍魚機」。
> 上游原本沒有 Capacitor／App 打包 skill；Web 遊戲本身與 Web 素材打包仍是 ark-web-game。

- 新 `ark-pixi-release`（executor、ops、experimental）：V1 Compatibility Gate —— 只檢查、不建置、不安裝、不改專案
  - `preflight.py` 總入口＋`check_versions`（只認 lockfile 解析版本，npm／pnpm）／`check_dependencies`／`check_vite`／`check_capacitor`／`check_ios`（workspace／scheme 自動偵測；非 macOS 的 Xcode 段回 SKIP）／`check_android`（認 Capacitor variables.gradle、簽章密碼不得寫死）
  - 統一退出碼 0／1／2／5／6／7＋8（UNVERIFIED，規格 Q-7 待拍板）；**部分平台成功一律 NOT READY**
  - 報告 `reports/compatibility.json`＋`release-summary.md`，每項附「改成什麼」
- 測試 40 passed：14 條規則各有壞樣本（必紅），另測不寫入專案、停用平台不計入、Linux 上 iOS 為 UNVERIFIED
- 實跑：aidev 單人全城屍控 → NOT READY（exit 2）：pnpm 未安裝、PixiJS 8.6.6／Vite 6.4.5 不在測試線、尚未接 Capacitor、無 JDK／Android SDK
- 影響：新 skill，消費端要用再 `skills_sync.py install ark-pixi-release`

---

## 2026-12-06 (ark-svg-animation 1.5.0 —— 年節題材圖示)

> aidev 回貢（捕魚福星缺口報告 G-6）：福星高照4 的高分符號原本只能用金條／寶箱／鈴代替元寶、燈籠、爆竹、銅錢、橘子。

- `icon` 新 5 種：`yuanbao`／`lantern`／`firecracker`／`cash`／`orange`（texture／flat 皆可、可放 `plate` 底板）；舊 17 種圖示逐位元組不變
- 測試 `gamekit_m12.test.mjs`（登錄、verifyKit、彼此不同、逐位元組快照 `snapshot-1.5.0-icons.json`）；全套 88 項綠

## 2026-12-04 (ark-pixel-animation 1.3.0、ark-svg-animation 1.4.0 —— 老虎機美術規範)

> slot-bot 回貢（Paddy TG 12-04「更新 svg 和 pixel skill 開發老虎機美術規範」）：宙斯試做 HUD v2（參考魚機 HUD v3）與符號 v2，方向經 Paddy 確認；
> 業界做法以網路整理（業界文章與工作室經驗，**沒有正式標準**）。只加文件，兩個 skill 的程式與輸出逐位元組不變。

- 兩邊各新 `references/slot-art-guide.md`：
  - 清晰度：畫面糊先查渲染 —— 畫布要照裝置像素比渲染（PixiJS `resolution`＋`autoDensity`），只設最近鄰不夠
  - 符號分級：高分分級框牌（金 → 銀 → 銅）、低分 A～9 不加底牌且縮小、深底配亮字、WILD／SCATTER 最亮且形狀最不同；svg 版對應 gamekit `frame`／`royal`／`badge`
  - HUD：DOM 疊層＋SVG 像素字／向量字形、版面（餘額／SPIN／押注 −＋／AUTO／快速／WIN）
  - 驗收清單：2／3 倍解析度截圖、剪影圖、一覽圖、實際格子大小
- SKILL.md：description 補規範一句與觸發詞（老虎機美術規範、符號分級、畫面糊…）；pixel 加「用在老虎機」小節；svg 版本表加 1.4.0
- 實例：slot-bot `pixi-client/games/classic-line`（`hudV2`、宙斯 `zs_` 符號）、結案報告 `docs/reports/review/2026-12-04-w1-rest15-closeout-and-ui-v2.md`

## 2026-12-04 (ark-game-prob 1.9.0 —— ps_diff 可直接讀分頁儲存格 `sheet[]`)

> aidev 回貢（SG-005b）：拳王 MG_Setting／FG_Setting 是自由排版，ps_extract 讀不到，規格 ⇄ 設定檔只能人工「已裁定」7 條。

- ark-game-prob 1.9.0：`ps_diff` 新選擇器 `sheet[<分頁>].<A1>:<B9>[@C,E,G]` —— 讀 ⓪ ref 層轉錄的分頁 CSV（map 頂層 `sheets:`，相對 map 檔；或 `--sheets <目錄>`），回傳逐列 2D，單列／單欄攤平成 1D，`@` 只取列出的欄；新轉換 `T`（轉置）、`num`（字串取第一個數字：「5+」→5、「combo3」→3）、`reverse`、`slice:a:b`（config_transform 常用）。分頁 CSV 不在 → missing-xlsx。既有選擇器與裁定行為不變
- 實例：拳王 22 條規則全部逐格一致（取代 SG-010 的 7 條人工裁定）；測試 `test_ps_diff_sheet.py`（含反證：設定檔改一格要擋）
- 影響：只多功能，既有 map 不用改；消費端 `skills_sync.py update --apply`

---

## 2026-12-04 (ark-game-prob 1.8.1 —— ps_mdmeta 也認 `ref:<id>`)

> aidev 回貢：GameStudio 機率站重跑 `ps_run --md` 時，ps_mdmeta 找不到 `ref:<id>` 的原檔會**默默把來源從 meta 拿掉**（PS-STALE／PS-NUM 跟著失去依據，而且不報錯）。

- ark-game-prob 1.8.1：ref 解析（`REF_PREFIX`、`ref_roots`、`ref_entry`、`locate_ref`）移到 `ps_common` 共用；`ps_mdmeta` 的 frontmatter `sources:` 寫 `ref:<id>` 時——本機有原檔就算 sha，沒有就沿用清冊 sha256 前 16 碼；清冊查無 id 才不記。`ps_lint` 行為不變
- 測試：`tests/test_ps_lint_ref.py` +1（mdmeta 留住 ref 來源）；**反證**：拿掉 ps_mdmeta 的 ref 分支 → 該項失敗
- 影響：只影響寫 `ref:` 的規格書；消費端 `skills_sync.py update --apply`

---

## 2026-12-04 (ark-game-prob 1.8.0 —— 機率規格書來源可寫 `ref:<id>`)

> aidev 回貢（GameStudio 製程閉環 G8：106 款還原件的來源寫死在另一台機器的 `/home/claude/...`，換機器 ps_lint 一律 PS-STALE「來源不存在」，PS-NUM 跟著失去允許集）。

- ark-game-prob 1.8.0：`ps_lint` 的 `meta.sources[].path` 多認 `ref:<id>` —— 查 `<遊戲>/ref/manifest.json` 的 `sources[id]`，在 `ARK_REF_ROOTS`（os.pathsep 分隔，優先）或清冊 `source_roots` 找原檔，找到照舊驗 sha；本機沒有原檔時新規則 **PS-REF warning**（清冊 sha256 與戳記相符才放行），查無 id／清冊 sha 與戳記不符仍是 PS-STALE error。相對路徑照舊（cwd 與 prob 目錄的上層）
- 測試：新增 `tests/test_ps_lint_ref.py` 5 項；**反證**：拿掉清冊 sha 比對 → sha 不符那項失敗
- 影響：只放寬「原檔在別台」的情境，既有絕對路徑／相對路徑判定不變；消費端 `skills_sync.py update --apply`

---

## 2026-12-04 (ark-svg-animation 1.3.0 圖檔軌 trace ＋ ark-pixel-animation 1.2.0 圖檔軌)

> aidev 回貢（11-20 PADDY 平台 0.3.0 交付包 `upstream-patches/0001`、`0002`，當時未推上游；12-04 從交付包補回）。svg 原標 1.1.0，因 1.1.0（humanoid）、1.2.0（工具圖示）已用掉而順延 1.3.0。

- ark-svg-animation 1.3.0：`scripts/trace.mjs`（零相依核心 `traceStoryboard`；CLI `--image`／`--check`／`--sheet`）把使用者自有的連續圖轉成向量逐格動畫；`references/trace.md`；`sheet.mjs` 匯出 `render`；規範 1 改為「產生器不讀圖，trace 是唯一讀圖入口」；生物與 gamekit 輸出逐位元組不變（`VERSION` 不動，trace 另有 `TRACE_VERSION`）。測試 84 過 3 跳過、verify_svg 通過
- ark-pixel-animation 1.2.0：`scripts/storyboard_to_pixel.py`、`scripts/sheet_export.py`（Pillow＋numpy；場景去背選用 opencv）把連續圖轉成像素動畫素材；既有動畫模式與 sprite sheet 模式不變。新增 `test_storyboard.py` 5 項（要 numpy；沒裝會跳過）
- 影響：消費端 `skills_sync.py update --apply`；只新增入口，既有輸出不變

---

## 2026-12-04 (ark-svg-animation 1.2.0 —— gamekit 5 種工具圖示)

> aidev 回貢（GameStudio／Game360 後台選單站別圖示；11-20 的 1.2.0 patch 遺失，依使用方需求重做）。

- `icon` 新增 `lens`（放大鏡）、`doc`（文件）、`dice`（骰子）、`chart`（長條圖）、`gamepad`（手把），同樣支援 theme、`profile: 'flat'`、`plate`
- `kit/slot.mjs` 新增 `ICON_ADDED`（圖示 → 加入版號）；`snapshot_lib` 計 1.0.0 快照時排除新圖示 → 舊 12 種圖示與其他 kind 逐位元組不變
- 測試：新增 `gamekit_m11.test.mjs`（登錄、verifyKit、互不相同、新圖示快照 `snapshot-1.2.0-icons.json`），全套 78 passed；`verify_svg.mjs` 通過
- 影響：消費端 `skills_sync.py update --apply`；只新增圖示，既有輸出不變

---

## 2026-12-03 (ark-game-proto 1.11.0 —— 新模型 fu-collect、fx3-climb＋整手 hook、SFMT 移植)

> aidev 回貢（福星高照4／3 的 ⑥ 機率可視化驗證，aidev `f253f85d2`、`182e28770`；消費端複本基準 r54 1.10.1）。

- 新玩法模型 `fu-collect`（5×4 收集盤）、`fx3-climb`（步步高升，C++ 移植引擎）＋各自 adapter 與 `goparity/<model>_trace.go`
- 通用 hook：`MODELS[..].hand`（整手由模型自理）、`mgPost`（每手 MG 額外抽值）；既有模型不受影響，既有 golden／core_test 照過
- `src/sfmt-rand.js`：SFMT19937 逐位元移植（＝Go portkit）；`go_parity.js` 支援 `rng=sfmt` 並比對 SFMT 耗用次數
- 測試：新增 `test_sfmt_rand_matches_go_portkit`；兩款本體測試同神燈慣例（線上機率不進 golden，含 `data/slot/fu-xing-gao-zhao-{3,4}` 的 repo 才跑）
- 影響：消費端 `skills_sync.py update --apply` 即可；aidev 本地複本與本版相同（不再是 LOCAL）

---

## 2026-11-20 (ark-game-quicktest 2.6.0 —— 魚機快測契約 v2：多人桌可接)

> aidev 回貢（技能缺口提案 OQ-1／契約 v2）：殭屍魚機是多人桌（座位、主動技能、兩段式第二段、屍王集火），v1 的固定旗標與必填 `per_fish` 接不上，只能留專案版 `qt_run.py`。

- `scripts/fish/qt_fish_run.py`：`runs[]` 除 `aim`／`seeds`／`shots`／`config` 外的鍵都當 fishsim 旗標、清單值展開成所有組合；頂層 `flags` 每個 run 都帶；每列 `config` 可寫 qt-config 的鍵或路徑（別名 run 不進 gate、不算打法敏感度）；`per_fish` 改選填（F-3 改 P3「未比對」）；gate 收所有 random 組合 × 種子並列 `gate.labels`；原始 JSON 檔名與報告 run 名稱帶旗標
- 向下相容：v1 qt-config 不用改，既有 22 項測試照過
- 契約 `references/fish-quicktest-contract.md` 加「契約 v2」節
- 測試 +5（展開與 gate 涵蓋全組合、任一組合帶外 exit 3、別名不進 gate、別名不存在 exit 2、per_fish 選填）；**反證**：換回 2.5.0 → 5 項全失敗；全套 55 passed

---

## 2026-11-27 (ark-agent-team-builder 3.3.3 —— 版號更正)

- **ark-agent-team-builder 3.3.3**：3.3.2 寫的「ark-agent-os 2.2.18 起」更正為 **2.2.19**（2.2.18 已是 11-26 的 Agent Gateway 版）

## 2026-11-27 (ark-agent-team-builder 3.3.2 —— port 規則：網站與 agent／API 各自設定)

- **ark-agent-team-builder 3.3.2**：「網站自動起在 health_port＋5000」改寫為正式規則 —— `health_port`（或 `TEAM_AGENT_PORT`）管 agent／API，`web.port`（或 `WEBSITE_PORT`）管網站，`web.port` 不寫才用 +5000；規劃時兩個都寫進 team.yaml（對齊 ark-agent-os 2.2.19 文件／範本，行為自 2.2.9 起已支援）
- 影響：只有文件；消費端照常 `mirror_sync` 即可

## 2026-11-20 (ark-agent-init 2.10.0 —— 驗收閉環：完成條件 → 證據 → 獨立驗收)

> 依 kiro-cli pstack 對照分析（`output/reports/2026-11-20-pstack-agent-workflow-gaps.md`）：13 個部署 445 個任務 0 個指定驗收者、完成附驗證方式僅 41%；
> 規則（反證、標籤不等於內容）寫在 AGENTS.md 但沒接到派工與交付。規格 `docs/specs/agent-verification-loop-spec.md`（kiro-cli）R-I1～R-I6。

- `SOUL-leader.md`：派工格式改五欄（問題／完成條件／不能變的事／要交的證據／大小），XS 可省；「自己做的不能自己驗」，驗收結論四種（通過／通過但有備註／不通過／無法判斷）
- `SOUL-worker.md`：流程改為確認完成條件 → 重現 → 做 → 同一方法自驗 → 附證據（驗不了報無法判斷）；**修正兩處與規範矛盾**：「更新 MEMORY.md」改寫 `memory/daily/`、「寫入 knowledge/wiki/」改寫 `raw/`（wiki 只由 ingest 產生）
- `assets/AGENTS.md` 新增「交代工作與驗收」一節：代理指標清單、無法判斷、獨立驗收、效能數字先算上限、依大小選流程、同一句提醒寫第二次就做成檢查
- 新 `assets/docs/verification.md`：build_kiro 在專案根產 `docs/verification.md` 驗證工具骨架（policy once）
- 只影響新建 workspace；既有專案的 SOUL／AGENTS 不回頭改
- 測試 65→69；**反證**：分別拿掉 Keep 欄、worker 改回寫 MEMORY.md、AGENTS 拿掉無法判斷、不產 verification.md，各 1 項變紅

---

## 2026-11-20 (ark-game-quicktest 2.5.0 —— 魚機快測理論命中率支援權重魚與特殊魚；ark-superpowers 1.4.1 —— 指紋新鮮度改比內容)

> aidev 回貢（計畫 `projects/aidev-bot/docs/plans/fish-kb-product-dev-plan.md`、提案 `docs/plans/2026-11-fish-skill-gap-proposal.md` 2026-11-20 更新）：
> 一般廳與 JP 改走 `qt_fish_run.py` 時，設定檔的權重魚（`weights`）與特殊魚（`totals`）沒有 `odds` → `enrich()` KeyError；aidev 先用轉接器 `scripts/fish/fishsim_contract.py` 補「理論視圖」繞過，本版把概念收進技能。

- ark-game-quicktest `scripts/fish/qt_fish_run.py`：新 `theory_gate()` —— 固定魚＝`odds`、權重魚＝依權重的倍率調和平均、命中後抽總倍率＝表加權平均（同 Go `FishInfo.Gate()`）；`feature` 在 `dynamic_features`（預設 1 旋風、2 閃光）的魚移到 `per_fish_dynamic`，不比對理論命中率；三者都沒有 → exit 2；`fields` 加 `weights`／`totals`／`feature`
- 契約 `references/fish-quicktest-contract.md` 理論值表與 qt-config 欄位同步
- 測試 +2（等效門檻與動態魚、缺門檻 exit 2）；**反證**：換回 2.4.0 的 `qt_fish_run.py` → 2 項都失敗；全套 50 passed
- ark-superpowers `scripts/doc_lint.py`：指紋新鮮度原本只比 mtime，git clone／checkout 後模板 mtime 較新 → 內容相同也拒跑（「fingerprints.json 落後於模板」，新 clone 必中）；改成 mtime 較新時重算指紋比內容，真的不同才拒跑。測試 `tests/test_fingerprint_freshness.py` 2 項（含反證：模板加一行 → exit 2）
- 未收：多人桌契約 v2（`seats`／`skill`／`second`、`aim: boss`）只在 aidev 提案，待審

---

## 2026-11-19 (ark-game-prob 1.7.2、ark-game-proto 1.10.1、ark-md-report 1.2.1 —— sha 戳記換行正規化：Windows 算的戳記在 Linux 不再誤判)

> aidev 回貢（盤點報告 `projects/aidev-bot/docs/reports/review/2026-11-19-aidev-product-sop-gap-analysis.md` F-6）：戳記與來源 sha 直接對原始位元組算，
> 同一份 md 在 Windows（CRLF）與 Linux（LF）checkout 得到不同 sha；huffnpuff-open-house 在 Linux 跑 ps_layout 11 error、ps_lint 7 個 PS-STALE，逐檔換回 CRLF 重算全部吻合（內容沒變）。

- 文字檔（不含 NUL）先把 CRLF 統一成 LF 再算 sha；二進位檔原樣（xlsx、png 不受影響）
- 比對時同時接受「正規化值」與舊版（原始位元組、LF→CRLF）值 → 庫裡既有戳記不用重蓋，任一平台都通過；新戳記跨平台一致
  - ark-game-prob：`ps_common.sha16`／新 `sha16_variants`、`sha16_ok`；`ps_lint`（PS-STALE 三處）、`ps_layout`（L-STAMP、L-PROB config、清冊）改用 `sha16_ok`
  - ark-game-proto：`review_build.sha16` 正規化、新 `sha16_variants`／`has_stamp`，html 戳記判定接受舊值
  - ark-md-report：`report_pair.md_hash` 正規化、新 `md_hash_ok`，`check` 接受舊值
- 測試：ark-game-prob `tests/test_sha_eol.py` 3 項、ark-md-report 契約測試 +1；**反證**：換回舊 `ps_common` → 3 項中 2 項失敗
- 實測（aidev Linux）：huffnpuff-open-house ps_layout 11 error → 0（PASS）、ps_lint PS-STALE 7 → 0；magic-lamp PASS；three-pigs 只剩真缺口 L-SPEC

---

## 2026-11-19 (ark-html-report 1.4.0 —— A4 文件版面：Markdown 直接轉多頁 A4 HTML)

> fish-bot 回貢（交接單 `docs/issues/2026-11-19-to-kiro-cli-ark-html-report-a4-document.md`）：專案計畫書、規格、報告是多頁文件，
> 現有的 `build_report_html.py`（捲動長文）和 A4 資訊圖卡（單頁手工組版）都不合。上游版以 fish-bot 的 `md_to_a4_html.py` 為基礎重寫。

- 新 `scripts/md_to_a4.py`：`@page A4`＋頁尾頁碼「N / 總頁數」、表格列／程式碼／引言／圖不跨頁切斷、標題不孤立、長表格每頁重複表頭
  - `--style` 五種風格皆可（讀 `references/styles.md` 的 token，預設 paperprint）；`--kick`、`--no-webfont`、`--list-styles`
  - 原稿 frontmatter 有 `source_skill: ark-md-report` 時自動寫雙軌戳記（與 `report_pair.py check` 相容）；`--stamp`／`--no-stamp`
  - mermaid 沿用同一棵樹裡 ark-md-report 的渲染；沒有時保留原始碼區塊並提示（不形成 skill 間硬相依）
  - 相對本地版的修正：frontmatter 容許 BOM／CRLF、不寫產生日期（deterministic）、內文 H1 與標題相同才拿掉、頁尾路徑不洩漏 home、拿掉寫死的專案字樣、不需 PyYAML
- 新 `references/a4-document.md`；SKILL.md §2.5 版面三選一、description 加觸發詞「A4 文件」「計畫書 A4」「規格書列印版」「轉 PDF 的文件」
- 測試 13 項；**反證**：分別拿掉 BOM／CRLF 處理、改回一律刪 H1、頁尾寫時間、頁尾放完整路徑，各自至少 1 項失敗
- 實測：fish-bot 計畫書 5 頁、決策報告 3 頁（headless chrome 列印，每頁頁碼正確）

## 2026-11-18 (ark-agent-team-builder 3.3.1 —— `@new_daily` 不再把 agent 自己記的蒸餾紀錄當成新活動)

> 3.3.0 只看 daily 檔案 mtime：agent 被叫醒蒸餾後會在自己的 daily 記一筆（雲端 slotverse 11-15、game ceo 11-18 實例），下週又被判成「有新 daily」→ 叫過一次就每週都叫，第二週起省不到。

- `new_daily_targets` 改以段落判斷：`## HH:MM` 在上次觸發之後、且內文不含 `蒸餾`／`distill`／`memory.md`／job 名稱／job 的 `ignore_keywords`；沒有時間標題的檔案整份算一段、以 mtime 判斷（寧可多叫不漏叫）
- `gated_jobs.json` 新欄位 `ignore_keywords`（選填）
- 測試 9→12：只有蒸餾自記→不叫、段落早於上次觸發→不叫（補一段觸發後的工作→叫）、自訂關鍵字；**反證**：3 項新測試在 3.3.0 程式上皆失敗

## 2026-11-18 (ark-agent-team-builder 3.3.0 —— 排程省 LLM：sched_gate 閘門＋範本改三種排程)

> 本機五隊（kiro／nana／ninja／paddy／wukong）稽核：閒置週約 160 個 LLM 回合 —— 排程 57（其中 34 個只是代跑指令）、broadcast_all 扇出約 36、套件啟動提示約 65。
> 雲端 game 11-17 先做了專用版 `scripts/sched_gate.sh`，本版通用化收進技能。

- 新 `scripts/sched_gate.py`：`type: command` 排程呼叫，有變化才經 daemon `/api/send` 喚醒 agent；port（`.env` TEAM_AGENT_PORT＞team.yaml health_port）與 token（`state/api_token`）自動偵測；
  規則 `tasks_open`（新）、`fingerprint`、`git_paths`、`new_files`（新）、`metric`，皆可 `max_skip_days` 保底；`target: "@new_daily"` 只喚醒自己 daily 有新檔的 agent（取代 broadcast_all）；`--check`／`--list`／`--dry`
  - 相容 game 的 `config/gated_jobs.json` 格式
  - 測試 9 項（每條規則都測「該觸發會觸發、不該觸發會跳過」；送出失敗不寫狀態；設定錯誤列出可用值；範圍是空的不算通過）
- 範本：`scheduler.yaml.tpl`（原每小時 13 次進度檢查）、`scheduler-full.yaml`（原每小時檢查＋每日摘要／維運／broadcast_all／ingest）改為閘門＋`_builtin:preflight`＋只保留內容產出類 LLM；新增 `templates/config/gated_jobs.json`＋`gated_prompts/`
- 新 `references/schedule-cost.md`：三種排程判斷表、閘門規則、扇出與套件啟動提示（後者已向 ark-agent-os 提需求）

## 2026-11-18 (ark-skills-sync 3.1.0 —— SKILL.md 開頭有 UTF-8 BOM 不再被判 BROKEN)

> game 回報：ark-agent-os 2.2.6 心跳的 skills 檢查把 99 個好的 skill 判壞（`broken=99`）。根因在本 skill 的 `skilltree.py`（套件內建一份同樣的程式）。

- 根因：讀 SKILL.md 用 `utf-8`（不是 `utf-8-sig`）→ BOM（`\ufeff`）留在開頭，`\A---` 對不上 → frontmatter 讀成空 → 判 BROKEN。BOM 來自 Windows 編輯（game 83 個 agent 複本是 2026-06-02 搬 `.kiro/` 佈局時寫進去的；上游 0 個）；aidev 先前也為此手動去過 24 個檔
- 修：`skilltree.py`／`skills_sync.py`／`audit_skills.py`／`backfill_metadata.py` 讀 SKILL.md 改 `utf-8-sig`，`parse_frontmatter` 先去掉 BOM（`git show` 讀上游的文字也可能帶）
- 測試 `test_bom_tolerance.py`：有 BOM（含 CRLF）判 OK；反證：沒有 name／沒有 frontmatter 的有沒有 BOM 都還是 BROKEN；另以修正前原檔實跑同一個檔 → BROKEN、修正後 → OK
- 🔴 套件（ark-agent-os）內建的是複本 → 需 paddy-bot 重新打包（議題單已開）才會讓心跳不再誤報；消費端也可先去掉自己檔案的 BOM

## 2026-11-17 (ark-svg-animation 1.0.0 —— 轉 active 進列車；aidev 複驗通過＋3 個建議)

> aidev 複驗（kiro-cli `docs/issues/2026-11-17-from-aidev-ark-svg-gamekit-0.10-verify.md`）：上次 3 項品質＋10 個新元素通過，可以 1.0.0；另附 3 個不擋版建議，本版一併處理。

- `royal`：放進同色系底板時字色自動改金（A 紅字配紅底看不清）；使用者指定 `color` 則照用；`color` 給錯型別改成「color 要給色碼字串」（原本 `h.slice is not a function`）
- `coin_burst`：改從中央往四周放射（原本像往下灑、擠在中間、第 5～7 格被底邊切掉）；位移上限＋重力＋幣徑設計成全程在框內，測試逐格逐枚檢查
- `jp_marquee`：改上下兩列，級別字放大（預設字高 ≥ 框高 22%，`labelSize` 可調），預設 600×170；燈泡不描邊（flat 最壞情況 23.8 KB，預算 24 KB）
- 狀態 experimental → **active**；版號照 semver（造型改變升 minor）
- 測試 62 項；pixi_check 全過

## 2026-11-17 (ark-wiki-engine 3.3.0 —— wiki_query L3 不再讓種子輸給鄰居)

> fish-bot 回報（kiro-cli `docs/issues/2026-11-13-from-fish-bot-ark-wiki-engine-ranking.md`）：查「逐發對照彙整」，BM25 第 2 名的正解 `parity-testing` 開全部層後掉出前 6，被 knowledge-map 等樞紐頁蓋過。

- 根因：`layer3()` 把種子（L1 前 3）排除在 L3 外 → 種子只拿一層 RRF 分數，鄰居（L1 有名次就）拿兩層；k=60 把名次差壓平，兩層必勝一層 → 等於懲罰 `related`／`[[ ]]` 寫得認真的頁
- 修：種子也進 L3、權重高於所有鄰居（依原名次）；種子清單先去重（同頁可能同時在 L0、L1）—— 採 fish-bot 建議 1️⃣（改動最小）
- 回歸測試 `test_query_l3_seeds.py`：A、B 強命中＋樞紐頁弱命中但互連 → A、B 必須在前；反證測試直接換回舊 `layer3` → 樞紐頁超車（另以 3.2.0 原檔實跑同 fixture：`hub1, hub2, a, b` vs 修後 `a, b, c, hub1, hub2`）
- fish-bot 實資料驗收：前 3 名與純 BM25 相同（`fish-ai-dev-sop`、`parity-testing`、`fish-quicktest`），鄰居排在其後（召回保留）
- 測試 132 項（全套）

## 2026-11-17 (ark-svg-animation 0.11.0 —— scene：關鍵字／參考圖取色 → 原創遊戲背景)

> Paddy：「遊戲背景參考關鍵字或上網找素材，轉成自創的 SVG 背景」；回應 aidev 回饋「通用 bg 沒題材感」。

- `scene` kind：關鍵字（中英子字串）→ 氛圍（10 種）＋元素（地標 7：宮殿、金字塔、神殿、城堡、寶塔、城市、房子；地形／植物／天空／粒子 18）→ 分層程序產生剪影場景；直式／橫式；`meta.recipe` 回報 mood／elements／landmarks／unknown
  - 避開單字誤中：「塔」會中金字塔、「山」會中火山 → 改用寶塔／佛塔、山脈／高山（測試鎖住）
- `palette.mjs`：參考圖（png／jpg／webp／svg）→ headless Chromium k-means 取 k 色＋自動分派場景角色；色數不足自動補混色；🔴 只取顏色、不描形、圖用完即刪（流程與界線見 `references/scene.md`）
- 實測：網路參考（Wikimedia Commons NPS 照片 CC BY 2.0）縮圖取色 → 產出沙漠夜景後刪圖；aidev 神燈寶藏背景取色 → 同構圖換成他們的配色
- 修：金字塔群側塔偏移用了縮放倍率而非像素（三座疊在一起）
- 測試 58 項；pixi_check 全過；texture 最大 13.1 KB（城市）

## 2026-11-17 (ark-svg-animation 0.10.0 —— aidev 回饋缺的 10 項：進場、倍率、次數板、資訊列、彈窗、載入條、金幣噴發、跑馬燈、魚潮、Boss 警示)

> aidev 試用回饋 §2（kiro-cli `docs/issues/2026-11-17-from-aidev-ark-svg-gamekit-feedback.md`）。共 30 種 kind。

- 老虎機：`fg_intro`（FG／Bonus 進場，動畫，次數圓章空槽）、`multiplier`（×2～×100，依倍率分色，burst／pill）、`fg_counter`、`info_bar`（1～5 格）、`dialog`（標題／0～2 按鈕／關閉鈕）、`loading_bar`（all／track／fill）、`coin_burst`（一次性 8 格，seed 決定軌跡）
- 魚機：`tide_banner`（兩層浪一循環捲一個波長）、`boss_warning`（警示斜紋＋脈動）、`jp_marquee`（燈泡追逐）
- 數字欄位一律可空槽（不給＝不出字），中文由遊戲疊
- 🔴 守門修正：接縫檢查的數字擷取會把色碼（`#ff3b5c` 的 3、5）當座標 → 只換顏色的跑馬燈被誤報「不等速 150 萬」；改為先去掉色碼（反證：半徑跳動仍會紅）
- 守門抓到：`coin_burst` 換 theme 輸出完全相同（只用金色）→ 光暈改取 theme；`tide_banner` 浪畫出橫幅外（flat 無裁切）→ 範圍自己收
- 測試 53 項；pixi_check 478 張全過；生物 texture 輸出不變

## 2026-11-17 (ark-svg-animation 0.9.0 —— aidev 回饋：粗體字、撲克字實心、FG 橫幅加份量)

> aidev 試用回饋（kiro-cli `docs/issues/2026-11-17-from-aidev-ark-svg-gamekit-feedback.md` §1）：轉 path 的字偏細、撲克字空心縮小不好認、FG 橫幅太細。

- 字：kit 預設粗體（`BOLD` 1.55；撲克字與 7 用 `ROYAL_WEIGHT` 1.85）；`label` 加 `weight` 參數；`measure`／`layoutText` 吃 `weight`，加粗時字距跟著加（不會黏字）
- `boldText()`：依「筆畫＋外框」精準算字高縮進框內，空字串回 null（＝空槽，renderer 自動略過）
  - 🔴 新測試反證抓到：第一版公式少算外框，BIG WIN 在 180 px 框實際 182 px → 改精確公式
- FG 橫幅：預設 760×280、緞帶佔 50% 高、上方徽冠（雙翼＋寶石）、`sub: ''` 空次數槽
- 生物 texture 輸出不變（快照）；測試 47 項；pixi_check 全過

## 2026-11-17 (ark-svg-animation 0.8.0 —— 對照 aidev 神燈寶藏補選項：寶箱材質、符號底板、執行期文字空槽)

> 計畫 M8 第一步：用 kit 重產神燈寶藏一整套，和 aidev `gen_art.py` 並排（31 個非專屬別名）。看出三個缺口，補上後兩邊逐項對得上（只剩 Logo、魔毯、彎刀是專屬）。

- 寶箱 `metal` 原本只改箱帶 → 改箱體（gold 金箱、silver 銀箱、bronze 木箱）；不給時照舊（theme 主色＋金箱帶）
- `royal` 加 `plate`／`plateColor`：aidev 整組符號都放同一種底板，kit 原本只有 icon 能放
- 執行期文字空槽：`jp_plate` `value: ''`（級別帶＋空金額槽，彩金數字由遊戲疊）、`fg_banner` `text: ''`（多語系時字由遊戲疊）—— aidev 兩者都是空槽，kit 原本把字燒死
- `assets/kit.slot.example.json`：符號改全 arch 底板、JP 改空槽；測試 43 項（反證：不支援材質報錯、空槽沒有字、有金額才兩組字）

## 2026-11-17 (ark-svg-animation 0.7.0 —— gamekit M7：魚機元素、kit.json 產生器；ark-web-game 0.13.0 —— generator 依副檔名)

> 計畫 kiro-cli `docs/plans/ark-svg-animation-gamekit-plan.md` M7。

- **ark-svg-animation 0.7.0**
  - 魚機 kind：`cannon`（1～5 級，`meta.anchor`＝底座圓心）、`bullet`、`net`（一次性動畫：`loop:false`，第 i 格 t＝i/(n－1)）、`bead`、`lock`（循環）；`COVERAGE` 加 aidev 魚機／貓魚（fish 6/6、cat-fish 3，魚種標記走 `creature()`）
  - 產生器 CLI：`gamekit.mjs --config kit.json --out <dir> [--only] [--list] [--profile]` → `<別名>.svg`、動畫格 `<別名>_<i>.svg`、`kit-manifest.json`；壞設定 rc＝2 並指出別名；範例 `assets/kit.slot.example.json`（31 個）、`kit.fish.example.json`（17 個）
  - 🔴 接縫檢查一律比 flat：M7 的鎖定框（4 重對稱轉 90°）在 texture 被誤判成跳 —— 和 M6 的壓扁放射光（texture 看不出跳）是同一個盲點的兩面：texture 的旋轉藏在 `transform` 屬性
  - 🔴 破壞性（experimental）：`badge` 參數 `kind` 改名 `type`（和 kit 設定的 `kind` 撞名，badge 根本沒辦法從 kit.json 設定）；傳舊名會報錯說明
  - 一次性動畫改驗「各格都不同」；測試 40 項；pixi_check 350 張全過
- **ark-web-game 0.13.0**：`wg_pack_assets` 的 generator 依副檔名 —— `.py` → python、`.mjs`／`.js` → node、`.json` → 同一 skills 根目錄下 ark-svg-animation 的 `gamekit.mjs --config`；產生器不存在／副檔名不支援／缺 node 時明說怎麼改；測試 17 項（反證：缺別名、不存在、不支援）

## 2026-11-16 (ark-svg-animation 0.6.0 —— gamekit M6：老虎機符號、介面、共用演出物（15 種 kind）)

> 計畫 kiro-cli `docs/plans/ark-svg-animation-gamekit-plan.md` M6。造型全為原創通用物件；aidev 兩款的角色、Logo、題材物件不收。

- 新 kind：`royal`（A／K／Q／J／10／9）、`badge`（WILD／SCATTER／FREE／BONUS）、`icon`（crown、gem、chest、coin、key、bell、trophy、star、seven、goldbar、clover、heart；可放進底板）、`frame`（1～3 級）、
  `reel_bg`／`reel_frame`（列×行參數）、`panel`、`button`（spin／auto／plus／minus／turbo／stop）、`bg`（rays／stars／sea）、`jp_plate`（四級＋金額）、`win_banner`（動畫 6 格）、`fg_banner`、`coin`（動畫 6 格）
- `asset()` 支援動畫 kind（`frames`、`meta.frames`）、`assetPhase()`；`COVERAGE` 對照表：magic-lamp 31/31、huffnpuff 27/27（非專屬 100%；專屬 3／18）
- draw：`g` 支援等比縮放 `s`（沒給時輸出不變，快照守門）；flat 的放射光暈改疊 6 層同心形狀（原本平均色是一整片實心圓）
- 🔴 守門抓到：Win 橫幅放射光先壓扁（y×0.5）再旋轉 → 轉 30° 不再對稱、每循環跳一下；**只有 flat 抓得到**（座標烘焙），texture 的旋轉藏在 `transform` 屬性裡、比對只差一個數字 → 改成不壓扁
- `verify_svg`：動畫 kind 驗各格同尺寸＋接縫；`verifyCoverage`；pixi_check 302 張全過；測試 34 項（反證：相位不回原點、對照表 kind 不存在、未知選項）

## 2026-11-16 (ark-svg-animation 0.5.0 —— gamekit M5：向量字形、theme、flat profile（PixiJS Graphics 相容）)

> 計畫：kiro-cli `docs/plans/ark-svg-animation-gamekit-plan.md`（Paddy 11-16 選 1：擴充本 skill 收魚機＋老虎機必要圖元素）。
> 參考 aidev 神燈寶藏／豬來蓋福 `gen_art.py`、魚機 `svg.ts` 的**做法**（造型與配色重新原創，不帶入任何專案素材）。

- 核心抽成 `scripts/draw.mjs`（生物與 gamekit 共用）；**texture 的 `creature()` 輸出與 0.4.0 逐位元組相同**（測試快照守門）
- 🔴 `flat` profile：讀 PixiJS 8.6.6 `SVGParser` 原始碼確認 —— polygon／polyline 的 points 用 `/\d+/g` 解析（小數與負號被拆開）、只讀 style 上色、子元素關不掉繼承的填色、不吃漸層（`url(#…)` 直接丟錯）／裁切／transform → flat 一律輸出 path／circle／ellipse＋完整 style，變換以仿射矩陣烘焙、漸層取平均色、略過裁切花紋
- `glyphs.mjs`：原創切角筆畫字（A–Z、0–9、`+ - × . , ! ? : / % $ ¥ #`），一律轉 path（aidev 兩款共 33 張圖依賴本機 CJK 字型）；未支援字元報錯列字
- `themes.mjs`：4 組原創主題（royal-gold、jade-jungle、deep-sea、neon-night）＋覆寫物件；漸層物件 `{ lg | rg }`，id＝定義內容雜湊（同 id 必同定義）
- `gamekit.mjs`：`asset(kind, spec)`；本版 kind：`label`（描邊字）、`plate`（arch／circle／shield／diamond 底板）；`list`／`preview`
- 守門：`verify_svg` 加 `checkFlat`、`verifyKit`（kind × theme × profile：確定性、禁 `<text>`、分類預算、換 theme 必變色）、生物 flat 504 格；`pixi_check.mjs` 用真的 PixiJS 與瀏覽器比形狀（遮罩擴 1 px 互相涵蓋率 ≥ 0.95）
  - 反證：texture SVG 餵 Pixi → 漸層丟錯；小數 polygon → 涵蓋率 0.456；texture 字 → 0.874（Pixi 不讀 linejoin／linecap）—— 全紅
  - 調整：原用 IoU，Pixi 不開抗鋸齒、細線差 1 px 就掉到 0.6～0.8（不是解析錯誤）→ 改擴 1 px 涵蓋率
- 測試 29 項（含 PixiJS 實機，需 `ARK_SVGA_PIXI`）

## 2026-11-16 (ark-svg-animation 0.4.0 —— 畫質：漸層立體感、三圓眼睛、貝茲身形、花紋裁切、glow；id 不衝突)

> 參考 fish-bot `svgart.ts`（D-285）的**做法**（只取幾何與渲染技巧；其配色取自公司素材，不帶入）。

- 核心新圖元：`path`（貝茲）、`eye`（眼白＋瞳孔＋反光）、`clip`（花紋裁切在身體輪廓內）、`g`（繞軸旋轉）；填色 `'grad'`（放射漸層亮→主→暗）、`'glow'`；新變體 `glow`（登錄表：火龍、光魟、金猴爺、孫悟空）
- 13 種 rig 主體改漸層、眼睛改三圓；`fusiform` 重寫：貝茲流線身形、尾鰭繞尾柄旋轉（`swing` 度）、條紋裁切在身體內、中線脊
- 🔴 id 設計：漸層／裁切 id＝種子＋外觀雜湊（變體、尺寸、朝向、配色、參數）＋狀態格號 —— 同頁內嵌多張圖不衝突（fish-bot 踩過「預覽頁漸層 id 互撞全部變綠」）
- `verify_svg`：新增 `checkIdsUnique`（同 id 必為同定義；完全相同的圖貼兩次不算衝突）；接縫比對前去掉 id／`url(#…)`（id 含格號數字，不是座標）
  - 守門抓到：`g` 在 rot＝0 時省略 transform → 第 0 格結構不同 → 改為有給 rot 就一律輸出
  - 反證抓到：外觀雜湊漏了 params（同物種不同體寬會共用裁切 id、切錯）→ 補上；反證：拿掉 params → 1 紅
- 最大單格 3.07 KB（轉輪蟹＋boss＋glow，長 160）；33 組 sheet 重產、PixiJS 8.6.6 全部讀進；測試 21 項

## 2026-11-16 (ark-svg-animation 0.3.0 —— M3：PixiJS spritesheet、references)

- `scripts/sheet.mjs`：每種一組 `<NAME>.png`＋`<NAME>.json`（TexturePacker hash，含 `anchor`、`animations.swim／catch`）＋`index.json`；作法＝把所有格依座標排進透明背景 HTML，headless Chromium 截一張圖即拼圖（與瀏覽器 `Graphics.svg()` 同引擎，座標自己排 → JSON 必對得上）；Chromium 依 `$ARK_SVGA_CHROME` → `~/.cache/ms-playwright` → PATH 找，找不到明說跳過（exit 3）
- `--check`：PNG 尺寸＝JSON、透明通道、每格非空白（內建最小 PNG 解碼，不引第三方）、animations 指向存在的格；`--pixi <pixi.min.js>` 在 headless Chromium 跑真的 `Spritesheet.parse`（實測 PixiJS 8.6.6 讀進 33 組）
  - 踩坑：內嵌 1 MB 的 pixi.min.js 讓 `--dump-dom` 撐爆 node 輸出緩衝（ENOBUFS）→ 改 `<script src>`；圖片非同步解碼在 dump 之後才完成 → 解析檢查改用同尺寸空 TextureSource（像素由 PNG 檢查負責）
- 33 種 sheet 7.5 秒產完；references：`consumer-contract.md`（引用方式、API、spritesheet 格式）、`species-registry.md`、`archetypes.md`
- 測試 17 項（新增 3 項：排版／JSON、拼圖尺寸不符與空白格反證、PixiJS 壞 JSON 反證）；缺 Chromium 或 `ARK_SVGA_PIXI` 時明說跳過

## 2026-11-16 (ark-svg-animation 0.2.0 —— M2：13 種體型、物種登錄表、gen／preview)

- 新體型 rig：`ray`（雙翼波動）、`flat`（緣鰭行進波、雙眼同側）、`puffer`（脹縮＋刺）、`lobster`（腹節、尾扇、觸角、前螯）、`cephalopod`（8 觸手行進波）、`jelly`（傘體收縮、觸手、`arc` 電弧）、`turtle`（前鰭划水）、`snail`（腹足波動）、`serpent`（節鏈行進波，取代 Spine 部件魚）、`token`（野牛／猴／孫悟空／貓魚徽章）
- `scripts/species.mjs` 物種登錄表（JS 模組而非 JSON：瀏覽器、node、Vite 都能 import）：fish-bot 海王2 上場魚種 33 種本體，有辨識特徵者指定配色；`creature()`／`classify()` 預設使用登錄表；gold 變體蓋過登錄表配色
- CLI：`list`、`gen --out`（逐格 .svg＋manifest.json）、`preview --out`（單檔 HTML，依 size 縮放、點一下看被捕）
- boss 外圈調細調淡（原本搶過魚身）；verify 預設樣本＝登錄表全部＋前綴／旋風寫法；未登錄訊息改指 `species.mjs` 並列出合法體型
- 驗證：fish-bot 規格 §1.2 名單 40 個名稱 × 4 變體 `--strict` 全過、最大單格 2.39 KB（長 160）；測試 14 項；反證：把章魚體型拼錯 → 測試 2 紅＋verify 報未登錄

## 2026-11-16 (ark-svg-animation 0.1.0 —— 新 skill（experimental）：原創向量生物逐格動畫產生器，M1)

> 來源：kiro-cli `docs/specs/ark-svg-animation-spec.md`／`designs/`／`plans/`。Paddy 11-16：fish-bot 海王2「有海王圖用海王圖，其餘（缺圖魚、部件式骨架魚、素材沒建出來時）一律 SVG，像素圖退場」；上游原本沒有 SVG 動畫 skill（只有像素的 ark-pixel-animation）。

- `scripts/svg_anim.mjs`：零相依 ESM、瀏覽器與 node 共用；`creature(spec) → { frames: { swim, catch }, meta }`、`renderPhase()`；FNV-1a 種子＋mulberry32 只抽個體差、動畫只用相位函式 → 逐位元組確定；變體 twister／gold／boss；被捕曲線（閃白 → 抖動 → 縮小淡出）；facing up／right；拒絕外部圖片參數
- 體型 rig：`fusiform`、`shark`（S 形擺動）、`crab`（三腳步態、螯開合、配件 bomb／electrode／drill／wheel）
- `scripts/verify_svg.mjs`：確定性、安全（script／事件／href／url／style／text）、結構、單格 ≤ 4 KB、循環接縫（等速以中位數為準＋t＝1 週期性，容許對稱零件換位）、0 個物種＝失敗
  - 守門第一次跑就抓到轉輪蟹輪子一循環轉 90°（3 根輪輻 60° 對稱 → 首尾不接）→ 改 60°；反證：改回 90° → 紅
  - 接縫原本只比首尾，會把「畫面相同、零件換位」誤判；改兩段式。原本用平均當基準，一大步會把平均拉高而躲過 → 改中位數（反證抓到）
- 測試 `tests/svg_anim.test.mjs` 10 項：確定性、格數與 viewBox、facing、拒絕外部圖片、名稱解析、安全／結構／體積／接縫／確定性各自的反證、原始碼不用 Math.random／Date
- M2 起：其餘 10 種體型、物種登錄表（fish-bot 41 種）、`gen`／`preview`、`sheet`（PixiJS spritesheet）

## 2026-11-14 (ark-game-quicktest 2.4.0 —— 收編魚機快測：fishsim 輸出契約 × 打法模型 → gate／打法敏感度／命中率對理論)

> 來源：aidev 兩款魚機實跑（一般廳單人版、貓魚傳說）；提案 aidev `docs/plans/2026-11-fish-skill-gap-proposal.md` P-2（Paddy 2026-11-14 拍板）。
> 原技能只有老虎機範本；魚機沒有「一手」、結果還受玩家打哪條魚影響，快測要「開火模擬 × 打法模型」。貓魚 v1.1 random 三種子都過關，專打金魚卻 1.0144——只有多打法快測抓得到。

- **`scripts/fish/qt_fish_run.py`（新）**：讀 `qt-config.yaml`（tool／config／bet／per_frame／runs[aim, seeds, shots]／gate），編譯並平行跑專案的 fishsim → `rtp-report.json`（含 config／qt-config sha16）＋md（ark-md-report data 型，report_lint 過）＋html；路徑以 `--root` 為基準，`--out-dir`／`--runs-dir`／`--shots` 可覆寫；exit 0 過關／3 不過／2 執行失敗
  - gate：random 各種子總 RTP 都在 target ± tolerance
  - 打法敏感度：最偏打法偏離 > `aim_deviation`（預設 1%）標 P2、總 RTP > 1 標 P1；只跑 random 也標 P2（漏洞抓不到）
  - ⑤ 回填：各魚種命中率（game_rate ÷ 倍率）與附加獎勵率（drop_ppm）實測 vs 理論 95% 區間；欄位名可在 qt-config 覆寫
- **`references/fish-quicktest-contract.md`（新）**：fishsim 旗標與輸出 JSON 契約、理論值公式、Findings 規則；Go 模擬器留在各專案，技能只定契約與報告
- **SKILL.md**：description 加魚機觸發詞、資產地圖與決策樹加魚機、新增「魚機快測（2.4.0）」一節
- 驗收：貓魚傳說 v1.2 重跑 20M × 6 組，gate.totals 0.958037／0.957704／0.959714 與專案原報告逐字相同
- 測試：51 passed（新 20 項，假 fishsim 不跑 Go）

## 2026-11-13 (ark-agent-init 2.9.0 —— MEMORY.md 加上限與移出規則：滾動窗口、`memory_check.py` 守門、蒸餾健康度)

> 來源：fish-bot 交接單（kiro-cli `docs/issues/2026-11-13-from-fish-bot-ark-agent-init-memory.md`；報告 fish-bot `docs/reports/review/2026-11-13-fish-bot-memory-architecture-alignment.md`）。
> fish-bot 遷移後 MEMORY.md 四週 8 KB → 34 KB：範本只有「加一行里程碑」，沒有窗口、單行上限、移出規則；`--validate` 只數 `## 日期` 分節，清單式里程碑全是盲區。

- **`scripts/memory_check.py`（新，原型 fish-bot D-254）**：整檔 ≤ 20 KB、里程碑 ≤ 20 行、每行 ≤ 160 字、待辦 ≤ 15、`## 日期` 分節 ≤ 5，超標 rc=1 且每條附改法；`--rotate` 依月份 append 到 `memory/archive/`（冪等、位元組核對）；`--json`；`--selftest`；佈局自動判斷（`.ark/brain` 或 `.kiro/steering`）
  - 蒸餾健康度：`memory/memory.md` 仍是骨架或 > 14 天未更新 → ⚠️（不影響 rc）
  - 里程碑跑出「## 📌 近期里程碑」分節外 → 視為違規（守門讀不到 = 失效）
- **`build_kiro.py --validate`**：MEMORY.md 判定改呼叫 `memory_check.problems`（規則只有一份），並加蒸餾健康度警告；訊息措辭與舊版相容（「N 個日期事件分節」「KB > 20 KB」）
- **範本**：`MEMORY-template.md` 新增「🔒 常駐定案」（一行一條、改寫不追加），里程碑標題寫明窗口與單行上限；`assets/AGENTS.md`「記憶怎麼用」寫入上限與移出規則（單一權威）；`BRAIN.md` 第 3 條、`file-generation-rules.md` 同步
- **文件**：`memory-architecture.md` 新增 §2.1 上限與移出規則，§6 守門表補 3 項
- 實測：kiro-cli 19.4 KB（3 行 > 160 字）、paddy-bot 23 行（多行 > 300 字）、wukong-bot 1 行過長 → 都會紅；fish-bot（已修）通過並正確報蒸餾骨架警告
- 測試：65 passed（新 3 項）；反證：換回舊 `build_kiro.py` → 清單式里程碑與蒸餾警告 2 紅

## 2026-11-13 (ark-skills-sync 3.0.2 —— remove 掃引用改 git grep，不再掃 venv 卡住)

- kiro-cli 實跑：`remove` 列舊名引用時遞迴 grep 整個專案根，掃進 `venv`／`.venv-os` 超過 3 分鐘（原型只掃指定路徑，移植時放寬造成的回歸）
- 改用 `git grep`：只看已追蹤檔，排除 skills 複本、memory、output、knowledge、CHANGELOG；kiro-cli 實測 0.7 秒
- 測試 `test_references_to_tracked_only_and_skips_skills`（反證：換回遞迴 grep → 1 紅）；59 passed

## 2026-11-13 (ark-skills-sync 3.0.1 —— remove／--prune 遇到未提交修改不再拋 traceback)

- kiro-cli 實跑：`update --apply` 先把 ark-skills-align 換成 stub，接著 `remove ark-skills-align` → `git rm` 因有未提交修改拒絕、腳本直接 traceback
- 修正：目錄有未提交修改時預設**不刪**並列出修改（可能是本地客製）；確認可丟才帶新旗標 `--force`；`git rm` 失敗改為警告
- 測試 `test_remove_dirty_refuses_without_force`（反證：還原為舊行為 → 1 紅）；58 passed

## 2026-11-13 (ark-skills-sync 3.0.0 —— ark-skills-align 併入；專案自助安裝／更新／啟動檢查)

> 來源：kiro-cli `docs/designs/skills-sync-architecture-design.md`（Paddy 11-13：規範由 skill 與 ark-agent-os 套件帶著，不再同步進各 agent 的大腦／記憶）。
> 專案層原型 `kiro-cli/scripts/skills_sync.py`（另一 session 11-13）移入本 skill。

- **Breaking：`ark-skills-align` → `ark-skills-sync`**（`git mv` 保留歷史）。舊名成 deprecated stub，`scripts/` 留 7 支轉呼檔（align_sync／mirror_sync／check_consumers／audit_skills／gen_manifest／notice_build／backfill_metadata），套件 `skills_verify` 與各專案寫死的舊路徑過渡期照常可用
- **`skills_sync.py`（新入口）**：`status／plan／update／install／remove／doctor／residue`；依 `<.kiro|.ark>/skills-manifest.yaml` 決定根目錄要哪些（沒有 manifest＝以已安裝的為準、不增刪）；targets 預設 `.`＋`agents/*`、永不掃 `projects/*`
  - `doctor`：套件啟動檢查用、**離線可跑**；MISSING／BROKEN／RESIDUE，可選比對上游 STALE／LOCAL；`--repair` 只從套件內建版補 MISSING／BROKEN；掃到 0 個目錄不算通過；上游連不到不算失敗
- **共用模組**：`upstream.py`（上游優先序 `--upstream` → `$ARK_SKILLS_UPSTREAM`／`$ARK_AGENT_SKILLS_DIR` → manifest → `~/kiro-cli/github/shared/ark-agent-skills` → 公開 URL 完整歷史 clone 到 `~/.cache/ark-agent-skills`）；`skilltree.py`（tree_hash／contract_hash 由 gen_manifest 搬出、演算法不變 —— 46 個 skill 與 r40 manifest 逐一相同；`parse_frontmatter`、`skill_state`）
- **`mirror_sync` 2.17 行為**：上游有、本地同名目錄缺 `SKILL.md` → 報 `BROKEN`（原本當非 skill 略過 → 假綠燈；11-13 實測 8 agent×10 個空殼）
- 5 份 SOP：`sop-consumer-update`、`sop-install-remove`（manifest 格式、三段判準）、`sop-startup-doctor`（套件契約）、`sop-contribute-upstream`、`sop-release-train`
- 列車 manifest 改在 `ark-skills-sync/release/`；`check_consumers`、`align_sync`、`audit_skills` 查歷史時新舊路徑都認。⚠️ v2 matrix 以 raw URL 讀 `main/ark-skills-align/release/manifest.json` 的部署（只剩 aidev，服務停用中）會 404 → align_sync 停用，改用 skills_sync
- 引用改名：ark-skill-creator 2.0.3、ark-prompt-spec-validator 1.3.1、ark-agent-init 2.8.1、ark-agent-role-profile 1.5.1；pre-push hook、gen_readme、docs
- 測試 `test_skills_sync.py` 15 項（全 skill 57 passed）；反證：拿掉 mirror_sync BROKEN 分支 → 1 紅、`skill_state` 永遠 OK → 1 紅；audit P0／P1＝0（P2／P3 與 r40 相同）

## 2026-11-12 (ark-skills-align 2.16.0 —— mirror_sync `--root-only`；上游 clone 改到 github/shared)

> 來源：kiro-bot 上游搬家（kiro-cli `docs/plans/2026-11-12-skills-upstream-relocation-plan.md`）。kiro-cli 根目錄底下 `projects/` 是 15 個他人 repo，`--target ~/kiro-cli` 會越界改寫。

- **`mirror_sync.py --root-only`**：只掃 target 本身（plan／apply／check 皆適用）；測試 `test_root_only_skips_projects`（反證：讓旗標失效 → 1 紅）
- `references/mirror-sync.md`：上游 clone 位置改 `~/kiro-cli/github/shared/ark-agent-skills`、kiro-cli `.kiro/skills` 改為 kiro-bot 客製複本；舊「clone 搬 `.ark/skills`」作法作廢；補 `agents/*` 要逐個當 target、消費端不可 symlink 到另一個消費端
- 消費端 wrapper 已同步改預設上游：ai-workshop、game、hoyeah、nana-bot、ninja-bot（`check_skills_residue.sh`）、fish／slot／slotverse（`doctor.sh`，新增 `ARK_SKILLS_UPSTREAM` 覆寫）

## 2026-11-12 (ark-md-report 1.2.0 —— 公開版發佈工具：去敏 must、報告 HTML 產生器、公開版掃描)

> 來源：fish-bot、slot-bot 的報告發佈流程（2026-11-03 起多輪實跑）。兩邊工具各寫一份、規則已分岔，fish-bot 產 mermaid 報告還要用 `../slot-bot/` 相對路徑呼叫 slot-bot 的腳本。nana 提案、Paddy 選「併入 ark-md-report」。

- **`public_scan.py`**：兩層規則 —— 通用（commit 編號、IP、本機路徑、金鑰與 token、email、審查評等值）內建；專案敏感詞（內部 repo、主機、資料庫名、缺陷編號）用 `--rules <json>` 放專案 repo，不進共用技能。掃到 0 個檔案算失敗；`--json`；exit 0／1／2
  - commit 規則要求同時含字母與數字（排除純數字與 CSS 色碼）；「verdict」單字不算，只抓 `verdict: <frontmatter-contract 枚舉值>`
  - 實測：nana-bot 作品集上 fish-bot、slot-bot 既有公開版 34 個檔案，通用規則 0 命中
- **`build_report_html.py`**：由 slot-bot `kb_go_report/build_report_html.py` 一般化（拿掉專案字樣、可 import 的 `build()`、P0 嚴重度標色）；**併入 fish-bot `postprocess_mermaid_html.py` 的後處理**（標籤 CSS、刪未引用 `<symbol>`），預設開啟。附 `render_mermaid.mjs`、`report_html.css`
  - 修一個移植時的 bug：後處理原以 `figure.mm` 判斷是否補 CSS，新產出的頁面只有 `class="fig mm"`，CSS 永遠不會補（測試抓到，反證：改回舊條件 → 1 紅）
  - 實測：fish-bot 2026-11-06 MVP 製程報告公開版重建，mermaid 6 張、殘留 symbol 0、掃描 0 命中
- **`public_edit.py`**：`must()`／`must_all()`／`strip_frontmatter()`，目標必須剛好命中一次，否則拋 `EditMiss`
- 不收：fish-bot `svg_fit_check.py`（綁定該專案自繪 SVG 的 class 慣例，不通用）、各專案的去敏替換清單與簡報產生器
- `references/public-release.md`；SKILL.md 補「公開版發佈」一節
- 測試 `scripts/tests/test_md_report_public_release.py` 26 項（反證：拿掉 IP／本機路徑／email 規則各 1 紅）；ark-md-report 全部 40 passed

## 2026-11-10 (ark-wiki-engine 3.2.0 —— wiki_lint 孤立頁判定把 `related:` 雙向計入)

> 來源：kiro-bot 櫃 `2026-11-09-agent-backend-model-reorg` 已在 `related:` 宣告與改名頁相關，lint 仍報孤立；補一行連結要手寫 wiki（禁止），ingest 又跳過既有頁 → 沒有合法修法。

- 「相關」是對稱關係：A 的 `related:` 有 B（且 B 存在）→ A、B 都不算孤立；`[[b|顯示]]` 寫法也認得
- 🔴 三個邊界不給分：`overview`（ingest 預設 `related: [overview]`，算進去孤立偵測全滅）、指向不存在的頁、自我宣告
- 影響實測（本機各櫃孤立數 舊→新）：kiro-bot 1→0、shared 1→0、nana-agent 20→8、nana shared 22→9、ninja-agent 89→82、hoyeah-bq 48→9、hoyeah 25→3；抽查 hoyeah-bq 被放掉的 39 頁，關聯分散（單一目標最多 5 頁），沒有樞紐頁漏洞
- 測試 `scripts/tests/test_lint_related_symmetric.py` 6 項（反證：拿掉雙向 → 2 紅；拿掉 overview 排除 → 1 紅）；全套 130 passed

## 2026-11-10 (ark-wiki-engine 3.1.0 —— 新增 `wiki_taxonomy.py retag`：白名單建好後修存量頁 tags)

> 來源：kiro-bot 知識櫃首次建白名單（24 個 tag），存量 12 頁有 10 頁帶未核准 tag，卻沒有合法修法：wiki 禁手寫，而 `wiki_ingest` 遇既有頁回 `already_exists` 跳過、且只產空骨架 —— 重新 ingest 只能先刪頁，整理過的內容會被換成空章節。

- **新增 `retag` 子命令**：`--map old=new`（可重複，`new` 留空＝移除）＋`--drop-unknown`＋`--dry_run`＋`--by`＋`--json`
  - 只改 frontmatter 的 `tags:`（inline／block list 皆可），內文、BOM、CRLF 逐位元組保留；frontmatter 定位共用 `_wikilib._FM_RE`（AC-003）
  - 🔴 `--map` 目標必須已在白名單，否則 exit 2 且一個檔都不改 —— 不讓 retag 變成繞過受控詞彙的後門
  - 對照後會變成沒有 tag 的頁跳過並 exit 1；仍有殘留未知 tag 也 exit 1，訊息附「加 `--map …=<已核准 tag>` 或 `--drop-unknown`」
  - 每頁變更 append 到 schema 同層 `log.md`（`retag | 頁 | by | 舊 → 新`，與 approve 平行）；改完自動重建索引（`--no-index` 可關）
- 測試 `scripts/tests/test_taxonomy_retag.py` 10 項（反證：寫檔不保留換行 → CRLF 測試紅；對照目標不驗白名單 → 白名單測試紅）；全套 124 passed
- SKILL.md 決策樹與硬規則 1 補 retag（行數維持 220）；`references/scripts-reference.md` 補用法與 exit code
- 順帶：README 目錄重產（ark-browser-tool 4.0.0 後未重跑，contract 測試的 README 守門原本是紅的）

## 2026-11-09 (ark-browser-tool 4.0.0 —— 拿掉 Webwright，改為獨立 Playwright 劇本執行器)

> 來源：aiqa 網頁測試 SOP 設計（nana `projects/aiqa-team-agent/docs/designs/2026-11-09-web-test-sop-design.md`）；Paddy：不要另一組 LLM API、要能獨立跑腳本測 Web 介面。

- **⚠️ Breaking**：移除 Microsoft Webwright（需另一組 LLM API key、判定權在模型）與 `webwright_run`／`webwright_craft` MCP 工具設定。
  遷移：原「執行任務」改寫成劇本 `browser_tool.py run <scenario.yaml>`；原「產出可重用工具」→ 劇本本身就是可重跑資產。消費端 game-team-agent、paddy-bot ai-dev-agent 同步後需裝 `requirements.txt` 並 `python -m playwright install chromium`
- 新 `scripts/browser_tool.py`（form: executor）：`doctor`／`shot`／`run`；劇本 `browser-scenario/1`（goto／click 選擇器或座標／fill／read／eval／wait_until／wait_stable／expect…／offline／repeat）；判定在腳本，exit 0 PASS／1 FAIL／2 ENV／3 BLOCK；輸出 report.json＋report.md＋shots＋trace.zip＋console.jsonl
- Canvas／WebGL 遊戲：`browser: {gl: true}` 軟體 GL、座標點擊、頁面掛勾讀狀態；範例 `assets/examples/pgp-slot-smoke.yaml` 在 aidev 豬來蓋福（PixiJS＋Go，Docker Desktop）實測 5 局資產守恆與 HUD＝Server 結算全 PASS
- 網域守門（離開 `allowed_origins` → BLOCK）、頁面健康（page error／console error／4xx·5xx 預設判 FAIL）
- negative trigger 修正：`ark-quality-gates`（取代已 deprecated 的 ark-test-runner）
- 測試 `scripts/tests/test_browser_tool.py`（13 passed，本機 HTML 端到端）

## 2026-11-06 (列車 r36：ark-skills-align 2.15.1 —— mirror_sync 在 Windows 不再留下半刪的 skill)

> 來源：aidev mirror_sync 實際套用時連續撞到兩種 Windows 狀況，`apply_one` 先刪本地再改名，中途失敗會留下只刪一半的 skill。

- 刪除改用 `_rmtree`：唯讀檔（WinError 5）先清唯讀屬性再刪
- 替換順序改為「本地整個移開（rename，原子）→ staging 改名進位 → 再刪舊目錄」；移開失敗（目錄被別的程序當工作目錄鎖住，WinError 32）就退回**就地同步**（逐檔覆蓋、刪掉上游沒有的檔，鎖住的空目錄留著），本地不會半刪
- 測試 `test_apply_one_handles_readonly_and_in_place_fallback`（test_mirror_sync 20 passed）
- 實測：aidev 20 個落後 skill 全部對齊（ark-game-proto 1.10.0、ark-game-spec 2.10.0、ark-web-game 0.12.0、ark-wiki-engine 3.0.5…）

## 2026-11-06 (列車 r35：ark-game-spec 2.10.0 —— capture stage：實機取素材 → 競品分析素材包)

> 來源：aiqa（墨驗）歡樂聖誕取素材閉環 ⑥ Pack；原為 aiqa 專案腳本 `aiqa_asset_pack.py`，依「換專案還用得上 → 技能」技能化（nana `docs/reports/2026-11-06-aiqa-competitor-asset-capability-review.md` R-03）。

- 新 `scripts/gdd/gdd_capture.py`＋`gs_run --stage capture --capture <dir> [--repo] [--odds-json] [--out] [--no-zip]`：asset-map.yaml → gdd-pack → `gdd_run --export` →（有 analysis.md）`gs_bundle` → zip
- 賠率取機率設定檔 `odds[符號][連線數−1]`（列序＝`display_codes`）→ gdd `[5 連, 4 連, 3 連]`
- 守門 exit 2：截圖須 `_masked`、code 須在 `display_codes`、同碼僅一筆 `role: symbol`
- 觸發詞補「競品分析素材包、取素材打包」；測試 `test_gdd_capture.py`（3 passed；全套 60 passed、21 skipped〔需 ffmpeg〕）

## 2026-11-06 (列車 r34：ark-mobile-adb 2.6.1 —— aiqa_run 裝置失聯熔斷)

> 來源：aiqa-team 消費端本地修改回貢（mirror_sync 判定 LOCAL；與上游 2.6.0 economy batch 模式三方合併）。

- **aiqa_run.py**：rep 遇 `CONN_FAILED`（adb offline／BlueStacks 視窗消失）標 `device_lost`；連續 `DEVICE_LOST_LIMIT`（2）個 item 失聯即中止，剩餘 item 標 NEEDS_HUMAN，manifest／emit 帶 `aborted: device_lost` 與處置提示 —— 不再逐 item 撞死裝置等 900s 逾時
- 與 2.6.0 的 `--mode batch`（economy 連轉核帳）並存：`run_item(..., mode)` 參數保留
- 測試：新增 `test_device_lost_breaker.py`（連續 2 次中止／單次不中止）；全套 69 passed、1 skipped（`test_fake_full_chain_all_pass` 需 openpyxl）

## 2026-11-06 (列車 r33：ark-skills-align 2.15.0 —— Windows 雜湊與 Linux 一致)

> 來源：r31 推送時 Windows 上 audit 誤報 39 個 P1 `contract-changed-no-bump`，追到根因。

- `gen_manifest`（tree_hash／contract_hash）、`align_sync`、`mirror_sync`：雜湊與排序用的相對路徑改 `as_posix()`；原本用 `str(Path)`，Windows 是 `\`，與 Linux 產的 manifest 永遠對不上，contract glob（`scripts/**`）也比不到
- `audit_skills` 可達性檢查（SKILL.md 有沒有提到某檔）同樣改 `as_posix()`
- Linux 上結果**完全不變**（既有 manifest 仍有效）；實測 Windows 重算 45 個未改動 skill 全部與 r30 manifest 一致，Windows audit P0／P1 = 0
- 消費端影響：Windows 部署的 `mirror_sync` 以前會把所有 skill 判成「與 manifest 不同」，升到 2.15.0 後才正確
- 注意：工作區檔案若被存成 CRLF（git 視為相同），雜湊仍會不同 —— 雜湊讀實際位元組
- 測試 39 passed；`test_mirror_sync_picks_one_dir_per_workspace` 在 Windows 需 symlink 權限（WinError 1314，與本次無關）

## 2026-11-06 (列車 r32：ark-game-quicktest 2.3.1 —— cpp_trace MSVC 相容＋還原局 SOP W2 第 15～21 輪規律)

> 來源：aidev-team slot W2 批次（10-22～11-03）在 `projects/aidev-team-agent` 消費端的本地修改回貢（mirror_sync 判定 LOCAL）。

- **cpp_trace.py**：MSVC 專屬語法轉換（`long float`→`double`、`for each (X in Y)`→`for (X : Y)`）；GT 系 SpeedRun 可視化工具原始碼預設不編，連結出現 undefined reference 時自動不跳過重編（`skip_src_retry`）；`--define NAME=V` 直接改寫原檔已有的 `#define`（原本 -D 會被原檔蓋掉且無警告）；`-std=gnu++14`＋`-include cstdint`；include 路徑涵蓋 `*.hpp`；patch 腳本輸出以 errors=replace 解碼
- **references/restore-stages-sop.md**：補 W2 第 15～21 輪累積規律（+65 行：截圖版本判定、高波動款多 seed 判定、C++ UB 與權重邊界、換皮偵測等）
- 測試：game-quicktest 28 passed／3 skipped；cpp_trace py_compile 通過
- r32 manifest 一併涵蓋 r31 的 ark-game-proto 1.10.0（r31 未產 manifest）
## 2026-11-06 (列車 r31：ark-game-proto 1.10.0 —— 引擎回放試玩可貼符號圖)

> 來源：歡樂聖誕（ho-ho-ho）⑦ 試玩補素材（nana `docs/designs/2026-11-05-hohoho-asset-backfill-design.md` §5）。

- `stage.yaml` 新增 `symbol_images`（回放顯示碼 → 相對 `assets_base` 的圖）；`stage_build --symbol-images` 同義（可直接吃含該鍵的 stage.yaml）
- `stage_build` 與 odds 同段注入 `globalThis.REPLAY_ASSETS`，素材清單掃描也注入 → 單檔內嵌、資料夾版複製都算得到
- `replay/game.js` 依 REPLAY_ASSETS 掛 `sym_S<顯示碼>`（runtime 既有貼圖鍵），盤面沒出現的碼不收；沒給時輸出與 1.9.0 相同
- 修：只有圖、沒有 odds 時單檔註解引用 `odds.name` 會崩；`stage_build` VERSION 由 1.8.0 補到 1.10.0
- 測試：`test_replay_symbol_images`（11 passed、2 skipped〔需真瀏覽器〕）

## 2026-11-05 (列車 r30：ark-pixel-animation 1.1.0 —— sprite sheet 模式＋verify_pixel 驗網頁)

> 來源：nana-team Pixel Office 先行版（已上線）的結案回饋與技能計畫 S3～S5（`nana-team-agent/docs/plans/2026-11-05-ark-pixel-animation-skill-plan.md`）。

- **sprite sheet 模式**：`assets/chibi.js`（原創 Q 版角色產生器，唯一來源；名字 → 髮色×衣服×配件 216 種，同組不重複、決定性）、`assets/template-sheet.html`（動作預覽＋sheet，產生器由匯出腳本注入）、`scripts/export_sheet.py`（→ `char_<slug>.png` 112×96 RGBA＋`ark.pixel_character.v1` manifest，pixel-agents 版型相容）、`scripts/verify_sheet.py`（8 項：尺寸、alpha 只 0／255、不跨格、腳底第 31 列、色盤、走路接縫 ≤2px、動作變化、6 倍 contact sheet）
- 鐵律 3 補 sprite sheet 例外：背景透明，alpha 只能 0 或 255
- **verify_pixel.py**：目標可為 `http(s)://` 網址、`--canvas` 選擇器（多張 canvas 時警告）、viewport 自動容得下放大後畫布（`--viewport` 可覆寫）；說明 Playwright 預設隱藏捲軸
- 實測踩到：產生器註解含 `</script>` 內嵌後提早關閉標籤 → 注入時跳脫，測試釘住；閱讀格的文件被大頭擋住 → 改最後畫
- 測試：22 passed（新增 sprite sheet 11、verify_pixel 4）；反證：色盤外顏色、半透明邊、跨格、浮空腳各自紅且訊息指出格子；audit P0／P1=0、prompt_lint 100/100

## 2026-11-05 (ark-skill-creator 2.0.2：description eval 腳本修 Windows 執行)

> game-team 消費端於 Windows 跑 description 優化時發現。

- **run_eval.py**：讀 `claude -p` 串流改用背景執行緒＋queue（Windows `select()` 不支援 pipe → WinError 10093，整批 eval 無法跑）
- **run_eval.py**：觸發判定由完整 command 名改為 `<skill>-skill-` 前綴比對 —— 平行 worker 會放多份只差 uuid 的 eval command，模型選到別份時原本誤判「未觸發」
- **improve_description.py**：`claude -p` 輸出以 UTF-8 解碼；偶發 exit 1（stderr 空，多為併發／限流）等 10 秒重試一次

## 2026-11-05 (列車 r29：新增 ark-pixel-animation 1.0.0 —— 復古像素動畫 executor)

> 來源：Paddy 提供的技能草稿（單一 SKILL.md）；nana-team `docs/plans/2026-11-05-ark-pixel-animation-skill-plan.md` S1／S2。Pixel Office（像素辦公室）角色動畫的基底，v1.1 再加 sprite sheet 模式。

- 新 skill `ark-pixel-animation`（view／executor／game）：鐵律 7 條、分鏡 → 2 秒測試版 → 驗收 → 正式版流程
- 草稿內嵌的範本與腳本拆檔：`assets/template-canvas.html`、`assets/template-pixi.html`（PixiJS 8.6.6，草稿只有說明，本次補成完整範本）、`scripts/verify_pixel.py`（改成可匯入的函式＋`--chromium`／`ARK_PIXEL_CHROMIUM`，環境缺件 exit 2）
- 兩份範本實跑驗收 `ok: true`（160×90、16 色用 15、10 FPS）；測試 7 passed，反證 4 項各紅：`globalAlpha` → 色盤外顏色、`Math.random` → 決定性、拿掉 `pixelated` → 放大非單色、FPS 24 → 範圍
- 守門：audit P0／P1 = 0（初版 P1×2 已修：description 指向 deprecated 的 ark-chart-generator、用到 ark-browser-tool 獨占詞「截圖」）、prompt_lint 100/100、README 重產

---

## 2026-11-05 (列車 r28：ark-agent-init 2.8.0 —— team MCP 進入點跟著套件走（R-12）)

> 來源：paddy-bot `docs/plans/ark-workspace-layout-os-plan.md` R-12（team MCP 模組改 `ark_agent_os.team_mcp`，舊名 shim 只撐到 3.0）。

- `build_kiro.py`：團隊根 venv 裝有 `ark_agent_os/team_mcp.py` → mcp.json 寫 `-m ark_agent_os.team_mcp`；偵測不到 → 照舊 `ark_team_agent.team_mcp`（1.x 與 2.x 都能跑）
- 備註：daemon 啟動時會依 `kiro_files.mcp_json` 重寫 mcp.json，本檔只影響「daemon 還沒跑過」的新骨架
- 測試 1 條；反證：還原 → 紅；ark-agent-init 62 passed

---

## 2026-11-05 (列車 r27：.ark 佈局 S4 —— 9 個 skill 腳本雙讀)

> 來源：kiro-cli `docs/plans/ark-workspace-layout-skills-plan.md` S4。規則：有 `.ark/ark.yaml` → `.ark/`（skills→`.ark/skills`、steering→`.ark/brain`），否則照舊 `.kiro/`；legacy 部署行為不變。

| skill | 版本 | 改了什麼 |
|---|---|---|
| ark-spec-executor | 2.1.0 | `run_plan` 派工 prompt 的 SOUL 路徑跟 agent 工作目錄佈局走；`report_gen` 找 loop-rules 先 `.ark/skills` |
| ark-agent-team-builder | 3.2.0 | `validate_team`：profile 戳記檢查的 SOUL、skills-matrix 版本鎖（`.ark/skills.lock`）跟佈局走 |
| ark-game-proto | 1.9.0 | `proto_common` 找 ark-game-prob 先 `.ark/skills`；`stage_build` 認 `.ark` 或 `.kiro` 的 aidev 根；`engine_trace_batch` 產生的指令依本 skill 實際所在目錄 |
| ark-web-game | 0.12.0 | `smoke_ws.js` 預設技能路徑、e2e 範本找 `stage_build.py` 先 `.ark/skills` |
| ark-agent-bot-builder | 3.3.0 | `validate_agent`：`.ark` 佈局要求 `.ark/brain/` 而非 `.kiro/steering/` |
| ark-superpowers | 1.4.0 | pre-commit hook 找 checker 先 `.ark/skills` |
| ark-github-cli | 1.1.0 | `wrapup_check` 略過 `.ark/` |
| ark-game-quicktest | 2.3.0 | 缺 ark-game-prob 的安裝說明補 `.ark/skills` |
| ark-mobile-adb | 2.6.0 | 判準出處補 `.ark/brain/CODE.md` |

- 剩下 AL-034 命中 5 個 skill（ark-agent-init、webapp-generator、bot-builder 的 build_agent、team-design、wiki-engine）都是**產生器**，屬 S3，等 ark-agent-os 2.2 能讀 `.ark` 再改（現在就產 `.ark` 會讓 daemon 讀不到）
- 測試：雙讀 5 條（spec-executor 2、team-builder 2、stage_build 1）；反證三支各還原 → 各 1 紅；改到的 skill 既有測試全過（ark-mobile-adb `test_fake_full_chain_all_pass` 在未改的 main 一樣失敗，非本次引入）

---

## 2026-11-05 (列車 r26：ark-skills-align 2.14.0 —— .ark 版本鎖、稽核規則、上游 clone 特例)

> 來源：kiro-cli `docs/plans/ark-workspace-layout-skills-plan.md` S2 T2.2／T2.3／T2.5（接 r25 的雙讀）。

- **T2.2 版本鎖**：`mirror_sync apply` 在 `.ark` 佈局寫 `.ark/skills.lock` 的 `mirror` 區塊（上游 repo、commit、各 skill version＋tree_hash）；與 align_sync 的 `agents` 共用一檔、互不覆蓋。新 verb `mirror_sync check`：手改、缺複本、沒鎖 → exit 1；legacy 佈局明說跳過
- **T2.3 稽核規則**：AL-034 `kiro-path-in-script`（P2；腳本寫死 `.kiro`、沒有 `.ark` 雙讀；測試檔與 `cli.kiro.dev` 網址不算）、AL-035 `doc-kiro-layout-only`（P3；文件只講 `.kiro/steering`）。首跑命中 14 個 skill／27 支腳本、6 個 skill 文件，與 S1 盤點一致；S3／S4 完成後 AL-034 升 P1
- **T2.5 上游 clone 特例**：kiro-cli 的 `.kiro/skills` 是上游 clone 本身 → 遷移步驟寫進 `references/mirror-sync.md`（clone 搬 `.ark/skills`，`.kiro/skills`、`.claude/skills` 留 symlink，8 個消費端 wrapper 不用改）
- 測試：mirror_sync 鎖 4 條、稽核 5 條；反證：拿掉寫鎖／check 永遠 0／覆蓋整檔各紅；稽核退回子字串比對（被 `CFG.arkIdPrefix` 騙過）或關掉規則各紅

---

## 2026-11-05 (列車 r25：ark-skills-align 2.13.0 —— .ark 工具中立佈局雙讀)

> 來源：kiro-cli `docs/plans/ark-workspace-layout-skills-plan.md` S2（Paddy 11-05 拍板 R-1～R-8）。ark-agent-os 2.2 起部署可遷移到 `.ark/`，技能端先改好、3.0 前雙讀。

- 新增 `ark-skills-align/scripts/ark_layout.py`：有 `.ark/ark.yaml` → `.ark/` 佈局，否則照舊 `.kiro/`（只建了 `.ark/` 目錄不算已遷移）
- `mirror_sync`：每個 team 根／`projects/*` 各自判佈局，`.ark` 佈局寫 `.ark/skills`；同一目錄只取一處
- `align_sync`：技能落點、版本鎖（`.ark/skills.lock`）、驗證狀態（`.ark/runtime/skills.verify.json`）跟佈局走；legacy 佈局路徑完全不變
- 根 `scripts/check_consumers.py`：已部署複本同時掃 `.ark/skills/` 與 `.kiro/skills/`
- ⚠️ 交套件端：ark-agent-os `skills_verify.py` 目前只讀 `.kiro/skills.verify.json`，ark 佈局要改讀 `.ark/runtime/`
- 測試：`test_ark_layout.py`（6 條）＋ check_consumers `.ark` 案例 1 條；全部 279 passed；反證：三支腳本各自還原舊版 → 各 1 紅

---

## 2026-11-03 (列車 r24：ark-db-query 3.0.3 —— troubleshooting 補 BQ 憑證兩個陷阱)

> 來源：ninja-team-agent 根層 `skills/ark-bq-credential-triage`（本地 SKILL.md，不在 Kiro 載入範圍）。依「整合進現有 skill、不新增」原則，通用部分併入 ark-db-query。

- `references/troubleshooting.md` 新增「憑證檔 was not found／could not determine credentials」：相對路徑 GAC × 排程 cwd 非專案根（2026-09-01 ninja product 刊中斷兩天的根因）、三查指令、`db_health.py` 診斷、從非專案根 cwd 驗證
- 新增「No module named 'google.cloud'」：agent 打系統 python 而非 venv（2026-08-14 ninja 專案刊 KPI 全缺的根因）
- 去除消費端寫死值（金鑰檔名、`find_project_root`／pipeline 專名），只留通用判準；純文件，scripts 未動

---

## 2026-11-02 (列車 r23：ark-agent-cli 2.4.4 —— kiro 信任工具名對齊 kiro-cli 2.34)

> 來源：team 1.13.14 在 nana 做 TG `/job` 實測失敗（paddy-bot `docs/reports/2026-11-02-team-1.13.14-15-tg-field-test-closeout.md` P-2）。

- **kiro-cli 2.34 內建工具改名**（讀檔 `read_file` 等）。read-only 原本只信任 `fs_read` → 讀工作區外的檔（背景 job 的 prompt 檔在 `~/.ark/agent-jobs/`）被擋
- 改為新舊名並列：read-only＝`fs_read,read_file,list_directory,file_search,grep_search`；workspace＝唯讀＋`fs_write,str_replace,fs_append,execute_bash`
- ⚠️ 實測 2.34 非互動模式 `execute_bash` 列在 `--trust-tools` 仍被擋（只有 `--trust-all-tools` 放行）→ kiro 的 workspace 實際只能讀寫檔；寫在 `references/backends.md`
- ⚠️ 另記：`--agent <name>` 指向的 agent.json 沒宣告 `tools` 時，2.34 非互動只給 MCP 工具、無內建讀檔工具（team 1.13.15 的 jobs 已改為 kiro 不帶 `--agent`）
- 測試：`test_kiro_tools_244.py`（2 條）＋`test_governance` 快照更新；反證：換回 2.4.3 映射 → 3 紅；agent-cli 全部 52 passed；真 kiro 2.34.2 以 read-only 讀工作區外檔案成功

---

## 2026-10-30 (列車 r22：ark-agent-cli 2.4.3 —— 補完 U-3，codex／gemini 背景 job 用量)

- 2.4.2 的 U-3 只對 claude 開 json（另兩家格式未驗證）。本版以真 CLI 實測（codex-cli 0.146、gemini-cli 0.53）後補齊：
  - **codex** `--json` 是事件流：回覆＝最後一個 `item.completed`／`agent_message.text`，用量＝`turn.completed.usage`（原本已會抽）
  - **gemini** `--output-format json`：回覆＝`response`，用量＝`stats.models.<model>.tokens`（可能多個模型，加總；output 含 thoughts）—— 原本完全抽不到
  - 🔴 **新發現**：gemini headless 在未信任目錄直接 exit 55 → 加 `--skip-trust`（只信任本次 session 的 cwd）。背景 job 常在新目錄跑，修前會整個失敗
- 測試夾具＝實測輸出；5 條（反證：換回 2.4.2 → 5 紅）；agent-cli 全部 50 passed；實跑 `agent_cli.call` 兩家都回乾淨 checkpoint JSON 與非 0 用量
- 兩家 CLI 不回報金額 → `cost_usd` 為空（不是 0）

---

## 2026-10-30 (列車 r21：ark-agent-cli 2.4.2 —— bot 接背景 job 實測的 5 個問題)

> 交接單：kiro-cli `docs/plans/ark-agent-cli-2.4.1-fixes-plan.md`（bot 依 alignment 計畫 P3 接上背景 job，以真 claude 跑時發現）。
> 版號用 2.4.2：上游 2.4.1 已被 r17 的 description 減肥佔用（只改文字）。

- **U-1（P1）** checkpoint 的 `actions`／`evidence_new` 寫成清單 → `int(list)` 崩潰、sub-agent 已 done 的 job 變 failed → 容錯計數
- **U-2（P1）** worker 例外路徑只標 failed、不補 result.md／不寫 inbox／不跑 notify_cmd → 改走 `finalize`
- **U-3（P2）** 背景 job 呼叫 claude 沒要 json → usage／cost 恆為 0 → claude 改要 `--output-format json`（codex／gemini 輸出格式未驗證，維持文字，usage 仍不可見）
- **U-4（P3）** `SKILL_VERSION` 停在 2.2.0 → 同步並加測試守門
- **U-5（P1）** read-only 下 sub-agent 寫不了 checkpoint、協定又沒說可印 JSON → 協定 1.2 明寫（worker 本就有從輸出撈 JSON 的退路）
- 測試 `test_fixes_242.py` 14 條；反證：換回 2.4.1 程式 → 13 紅（stdout 退路那條本就會過，屬既有行為）；agent-cli 全部 45 passed
- 🟡 消費端：ark_bot_agent 的 vendor 需重新同步（`tests/ark_bot_agent/test_vendor_skill_sync.py` 會轉紅提示）

---

## 2026-10-30 (列車 r20：修 r19 揭露的 5 個 bug＋盤點 M-6、O-4 收尾)

- **5 個 bug 修好、xfail 拿掉**（反證：5 支腳本換回原版 → 恰好 5 紅）：
  telegram-sender 2.2.0（`plain`／`none` 不送 parse_mode；JSON payload 與 multipart 一致略過 None）、
  book 1.3.0（book_lint 每本書重置 calibration_hit）、code-spec-validator 1.2.0（run_validator 認 `--target`；SKILL.md 更正「降級模式」—— wrapper 一樣需要套件）、
  release-notes 1.2.0（`--last N` 超過首 commit 以空樹為起點）、web-scraper 1.2.0（news_parser 範本 slug 消毒路徑字元）
- **O-4 ark-agent-init 2.7.1**：SKILL.md 831 → 413 行，逐檔產出規則、知識庫／記憶細節、Workshop 引導原樣搬到
  `references/{file-generation-rules,workspace-kb-memory,workshop-guide}.md`（非空行 0 遺失）；prompt_lint P2 4→2、verdict sound；61 測試綠
- **M-6 ark-webapp-generator 2.0.3**：維持 active（有腳本與測試、5 份安裝）。分界兩邊早已寫明，實際問題是觸發詞太廣
  （「建立專案」「Telegram Bot 開發」「加入 TG bot」會把要 bot 的人帶離預設路徑）→ 收窄為「明確要不依賴 ark 套件的獨立應用」，並寫明預設走 bot／team-builder

---

## 2026-10-30 (列車 r19：align_sync apply 實作＋盤點 O-3 補測 10 個 skill)

> 計畫：kiro-cli `docs/plans/align-sync-apply-and-o3-tests-plan.md`。

- **ark-skills-align 2.12.0：`align_sync apply` 實作**（原為空實作「留 W2」；v2 規格 AC-11／AC-13）
  - 從上游本機 clone 歷史中「manifest 的 release 等於列車」的 commit `git archive` 取檔 —— **不信 manifest 的 `commit` 欄位**：
    r12～r18 發版流程「commit → 產 manifest → amend」讓它指向 amend 前、不在 main 的孤兒 commit
  - tree_hash 對上 manifest 才換上（先放旁邊再換名，失敗不留半套）；寫 lock（version／tree_hash／source／tier）；exit 0／1／2／10
  - 5 條測試（反證：改用 working tree、跳過 hash 驗證、忽略 --yes 各 1 紅）；實測對 r18：plan 17 → 兩波 apply → plan 0、verify P0/P1=0
  - 🔴 **發版流程改正**：manifest 另開 commit，不再 amend（本班起）；consumer-contract 範例網址修正（原 manifest_url／index_url 皆 404）
- **盤點 O-3：10 個有腳本沒測試的 skill 補行為測試**（97 passed、1 skipped、5 xfailed；每個至少一次反證；skill 程式零改動；各升 minor）：
  community-cli 1.2.0、telegram-sender 2.1.0、md-report 1.1.0、book 1.2.0、daily-news 2.2.0、agent-role-profile 1.5.0、
  agent-team-design 1.4.0、code-spec-validator 1.1.0、release-notes 1.1.0、web-scraper 1.1.0（Office 四件為官方鏡像，不在範圍）
- **測出 5 個 bug（`xfail(strict=True)` 標記，待修）**：
  1. telegram-sender `tg_send.py`：`parse_mode="plain"` 原樣送給 Telegram（SKILL.md 說合法，Telegram 回 400）
  2. book `book_lint.py`：模組層 `calibration_hit` 不清空，同一行程連 lint 兩本會漏報
  3. code-spec-validator：SKILL.md 示範 `run_validator.py --target .`，wrapper 不認 `--target`，把它當 project_root
  4. release-notes `changelog_gen.py`：`--last N` 涵蓋到第一筆 commit 時 `HEAD~N` 不存在，統計被吞成 0
  5. web-scraper 範本：slug 只換空白，標題含 `/` 時寫檔失敗，整批文章都不落檔

---

## 2026-10-30 (列車 r18：align_sync 角色集合為空的根因 —— manifest 補 tiers_default)

> 計畫：kiro-cli `docs/plans/align-sync-tiers-default-plan.md`（r17 實作時發現）。

- **根因**：`align_sync` 用 manifest 的 `tiers_default` 算每個 agent 的 base＋角色 skill，但 `gen_manifest` 從沒產過這個欄位 → 角色集合恆為空、只剩 `extra`；
  拉不到 manifest（網址錯、斷網）時也照常往下算 —— plan 看起來「差異很少」，其實角色 skill 全部漏掉
- **ark-skills-align 2.11.0**：
  - `gen_manifest`：manifest 帶 `tiers_default`（來源 ark-agent-init `role-skills-map.yaml`，唯一權威）—— **本班 r18 起**才有
  - `align_sync plan`：manifest 拉不到、或沒有 `tiers_default` → 印原因與正確網址、exit 2，不再產出看似正常的 plan
  - 新測試 5 條（`test_align_sync_tiers.py`）；反證：換回舊 align_sync → 2 紅、manifest 拿掉欄位 → 1 紅
- 🟡 消費端：aidev 的 `skills-matrix.yaml` 仍是 404 舊網址 `main/release/manifest.json`，需自改為 `main/ark-skills-align/release/manifest.json`
- ⚠️ 未補：`align_sync apply` 仍是空實作（原規劃 W2）；目前各專案實際用 mirror_sync 對齊

---

## 2026-10-29 (列車 r17：盤點 O-1 遊戲 skill 依 domain 分流＋O-2 description 減肥)

> 計畫：kiro-cli `docs/plans/skills-o1-o2-domain-desc-plan.md`。

- **O-1 實測**：安裝走角色表（align_sync：base ∪ 角色 ∪ extra），通用角色表本來就沒有遊戲 skill；現有遊戲 skill 複本全在遊戲相關專案。缺口只在「角色庫沒有宣告領域」：
  - ark-agent-role-profile 1.4.0：角色檔加選填 `domain: general | game`（schema 受控詞彙）；game-designer、marketing 宣告 game；data-analyst 是通用角色 → 拿掉 ark-retention-analysis（遊戲專案用 extra 補）
  - ark-skills-align 2.10.0：新守門 **AL-033 `general-role-game-skill`**（P2）——通用角色（role-skills-map、未宣告 game 的角色檔）列了遊戲 skill 即報；反證兩向（拿掉 marketing 的宣告 → 紅、停用規則 → 2 紅）
  - 過期網址：ark-agent-init 2.7.0 `clone_skills` 的 `ark-kiro-skills`（靠 GitHub 轉址才通）→ `ark-agent-skills`；ark-agent-team-design 1.3.0 `gen_team` 的 manifest_url 少 `ark-skills-align/`（**實測 404**，align_sync 拿不到 manifest 會靜默只裝 extra）
- **O-2**：11 個 description > 700 字 → 只改寫前段功能敘述，「使用此 skill 當…」觸發清單與「不適用於」**逐字保留**（腳本驗 11/11 尾段一致），原前段移到正文「功能總覽」不丟資訊。
  1249→623（mobile-adb）、1060→601（game-spec）、其餘 9 個 ≤ 529；prompt_lint 無退步（PL-020 > 1024 字 2 筆消失）。各升 patch：agent-cli 2.4.1、book 1.1.3、game-prob 1.7.1、game-proto 1.8.1、game-quicktest 2.2.2、game-spec 2.9.1、github-cli 1.0.1、mobile-adb 2.5.2、weknora-cli 1.1.1、game-report 0.2.8、web-game 0.11.2
- ⚠️ 已知未修：align_sync 依賴 manifest 的 `tiers_default`，但 gen_manifest 產的 manifest 沒有這個欄位 → 角色 skill 集合為空（目前只有 aidev 用 skills-matrix）；另立案

---

## 2026-10-29 (列車 r16：ark-agent-cli 2.4.0 —— 吸收 ai-qa-agent prototype 的營運治理)

> 來源：`ark-agent-cli-v2.4.zip`（以 main 2.2.1 為基準開發）。依 10-28 判準先 diff 確認基準 → **疊加不覆蓋**：保留 2.2.2 的 description 改指（否則回退成指向已 deprecated 的 ark-llm-tools，AL-032 會擋）。

- **Breaking**：`build_argv` 回三元組 `(argv, stdin, prompt_file)`（codex／claude／gemini 走 stdin、kiro 走 prompt 檔 —— Windows 長 prompt 不再 WinError 206）；
  spawn 預設 `--access read-only`；`exec --cmd` 含 shell 控制字元需 `--allow-shell`
- 空轉熔斷（checkpoint 協定 1.1：`actions`／`evidence_new`）、handoff grace kill、用量統計（`usage`）、finalize（含孤兒自動收尾）、`gc`、`watchdog`
- 新測試 11 條（`test_governance.py`），共 31 passed；設計來源 `references/v2.4-governance-plan.md`
- ⚠️ 版號：破壞性變更但作者定為 minor（2.2→2.4）；目前沒有 skill depends_on ark-agent-cli，不影響範圍解析

---

## 2026-10-29 (列車 r15：盤點第三批 M-5 —— 三個品質類食譜合併成可執行的 ark-quality-gates)

> 規格：kiro-cli `docs/specs/ark-quality-gates-spec.md`（Paddy 選方案②）。active 50 → 48。

- **新增 `ark-quality-gates` 1.0.0（form: executor）**：`scripts/quality_gates.py` 一支指令跑三道關，輸出 JSON＋Markdown，失敗 exit 1
  - tests：`<python> -m pytest`（有 pytest-cov 加覆蓋率、`--fail-under`）；0 個測試 → skip 並明說
  - lint：語法編譯檢查（標準庫，一定跑）＋ ruff（有裝才跑）
  - security：內建規則用 AST 判函式呼叫（`model.eval()`、`ast.literal_eval` 不誤報）＋密鑰／SQL 拼接 regex；有裝加跑 bandit、pip-audit；`# nosec` 可標記刻意用法（略過數會顯示）
  - 🔴 缺工具一律 skip＋安裝指令，`--strict` 時 skip 算失敗；11 項測試（反證：判定永遠 pass → 2 紅、shell 規則停用 → 1 紅）
  - 實跑本庫：env-doctor、agent-cli 各 2 處 `shell=True`（執行使用者設定的指令，屬刻意用法，未改動，消費端可加 `# nosec`）
- **ark-code-review、ark-security-audit、ark-test-runner → deprecated stub 2.0.0**；原產碼食譜逐位元組搬 `ark-quality-gates/references/recipes/`
- **獨占觸發詞**「覆蓋率」「line coverage」「pytest --cov」owner 改 ark-quality-gates（audit_skills、prompt_lint）
- 改引用（patch／minor）：ark-agent-init 2.6.4、ark-agent-role-profile 1.3.7（7 個角色）、ark-agent-team-builder 3.1.7、ark-browser-tool 3.0.2、ark-code-spec-validator 1.0.2、ark-mobile-adb 2.5.1、ark-web-scraper 1.0.2、ark-wiki-engine 3.0.5、ark-prompt-spec-validator 1.3.0、ark-skills-align 2.9.0

---

## 2026-10-29 (列車 r14：盤點第二批 —— 三個規劃類 skill 併入 superpowers 的工作模式)

> 計畫：kiro-cli `docs/plans/skills-batch2-m4-plan.md`（盤點 M-4）。active 53 → 50。

- **ark-superpowers 1.3.0**：新增「工作模式」路由 —— **plan**（原 ark-project-planning 6 步流程：釐清→規格→拆解→派工→追蹤→驗收）、
  **coauthor**（原 ark-doc-coauthoring 互動共筆＋讀者測試）、**files**（原 ark-planning-with-files 3-File Pattern）；
  原文逐位元組搬到 `references/modes/{plan-workflow,coauthor,files}.md`，description 598 字（含三模式觸發詞），`replaces` 宣告 4 個舊名
- **ark-project-planning 3.0.0、ark-doc-coauthoring 2.0.0、ark-planning-with-files 2.0.0 → deprecated stub**（保留 SKILL.md 與觸發詞）
- **獨占觸發詞**「派工」「共筆」owner 改 ark-superpowers（audit_skills、prompt_lint 兩處）
- **ark-prompt-spec-validator 1.2.0**：PL-017 豁免自己 `metadata.replaces` 列的舊名（與 audit AL-016／AL-032 同判準；superpowers 誤報 8→0）＋測試（反證：拿掉豁免 → 紅）
- 改引用（patch）：ark-agent-init 2.6.3（role-skills-map、AIBI／gamedev 角色、SOUL-leader 範本）、ark-agent-role-profile 1.3.6、ark-agent-team-builder 3.1.6、ark-release-notes 1.0.2；ark-skills-align 2.8.0（觸發詞 owner）

---

## 2026-10-29 (列車 r13：盤點第一批收尾 —— dashboard-health→env-doctor、uml→superpowers；check_consumers 認得 stub 型合併)

> 計畫：kiro-cli `docs/plans/skills-batch1-m2-m3-plan.md`（盤點 M-2、M-3）。active 55 → 53。

- **ark-env-doctor 1.1.0**：新增端點模式 `--endpoints`／`--sse`／`--endpoints-file`（`scripts/endpoints.py`，只用標準庫；任一失敗 exit 1 可接排程）＋ 8 項測試（本機 http.server：2xx／5xx／SSE／連不上；反證：狀態碼判斷改永遠通過 → 3 紅）。
  原 ark-dashboard-health 正文原樣搬 `references/dashboard-health.md`
- **ark-superpowers 1.2.0**：設計階段加「設計圖（Mermaid）」，原 ark-uml-generator 正文原樣搬 `references/uml-diagrams.md`；description 加 UML／序列圖／ERD／Mermaid 觸發詞
- **ark-dashboard-health、ark-uml-generator → deprecated stub 2.0.0**（保留 SKILL.md 與觸發詞）；接手者以 `replaces` 宣告
- **check_consumers（repo 根 scripts/）**：
  - 認得「已併入、stub 仍在」的名字：矩陣／SOUL／蒸餾設定寫舊名、或複本旁沒有接手者 → 回 1，訊息給「改成 X」；複本旁已有接手者 → 提示舊 stub 可刪。
    舊判準只看「上游已不存在」，r12 的 8 個 stub 全部漏網（實測：97 份複本缺接手者、30 處 sync 矩陣、28 份 SOUL.md 仍寫舊名）
  - 實作 v2 設計就規劃、從未落地的 `--impact --json`：與上一班列車（manifest 歷史）比 major 升版 → notice_build.py 的輸入
  - pre-push 原本建議了不存在的 `--impact`；改正並加測試「hook 建議的旗標必須存在」（反證：寫錯旗標 → 紅）
- 改引用（patch）：ark-agent-init 2.6.2、ark-agent-role-profile 1.3.5、ark-agent-team-builder 3.1.5、ark-skills-align 2.7.1（check_consumers／gen_manifest `--out` 用法）

---

## 2026-10-29 (列車 r12：8 個產碼食譜合併成 ark-pipeline-recipes；新守門 AL-032)

> 計畫：kiro-cli `docs/plans/ark-pipeline-recipes-merge-plan.md`（盤點 M-1）。active 62 → 55。

- **新增 `ark-pipeline-recipes` 1.0.0**：SKILL.md 只做「情境 → 食譜」路由，8 份食譜原樣搬到 `references/<名稱>.md`（腳本逐位元組比對 8/8 一致）
- **舊 8 個改 deprecated stub（2.0.0，Breaking）**：ark-anomaly-detector、ark-chart-generator、ark-cost-tracker、ark-etl-pipeline、ark-kpi-calculator、ark-llm-tools、ark-translator、ark-data-contract。
  🔴 stub **保留 SKILL.md**（mirror_sync 會跳過沒有 SKILL.md 的上游目錄），description 保留原觸發詞並轉址
- **新守門 AL-032 `ref-to-deprecated`（P1，ark-skills-align 2.7.0）**：active skill 的 depends_on／description／skill 內 `*.yaml` 指向 deprecated stub 即擋，訊息給出取代者。
  stub 存在時 AL-015／016 都會放行，舊引用會讓新裝的 agent 只拿到空殼。反證：放回一處舊引用 → 轉紅；停用規則 → 3 項轉紅
- **改引用**（patch）：ark-agent-init 2.6.1（role-skills-map、AIBI／gamedev 角色、skill-selection-map）、ark-agent-role-profile 1.3.4（9 個角色檔）、ark-agent-team-builder 3.1.4、ark-html-dashboard 1.0.3、ark-agent-cli 2.2.2、ark-retention-analysis 1.0.2；
  ark-game-spec 2.9.0（depends_on llm-tools → pipeline-recipes；`llm_adapter.py` 註解屬契約檔 → minor）
- 🟡 **消費端**：`mirror_sync` 會把已裝的舊目錄對齊成 stub，但**不會自動裝 `ark-pipeline-recipes`** —— 各專案同步後自行 `cp -r <ark-agent-skills>/ark-pipeline-recipes .kiro/skills/`

---

## 2026-10-29 (列車 r11：補版號債＋修兩個守門的根因)

- **補版號債**（r10 之後未升版）：ark-weknora-cli 1.1.0（kb_registry 三層查找）、ark-agent-team-builder 3.1.3（去 BOM）、ark-agent-cli 2.2.1（補連 `references/v2-design.md`，原為孤兒檔）
- 🔴 **「fingerprints.json 永遠別碰」的根因**：`ark-superpowers/scripts/build_fingerprints.py` 不解析參數，**連 `--help` 都重寫**這個被追蹤的檔（只差 generated 日期）
  → 每跑一次 CLI 契約測試就弄髒工作樹，manifest 也記到被改過的 tree_hash（r10 的 superpowers 即是）。
  修：superpowers 1.1.0 —— argparse、`--check`、內容沒變不寫檔；`test_cli_contract.py` 加「`--help` 不得改動 skill 目錄既有檔」（反證：換回舊版即紅）
- **AL-103 誤報修正**（ark-skills-align 2.6.1）：Breaking 說明寫在新主版號的 `X.0.0` 那一行即可（agent-cli「2.0.0 — Breaking」原被 2.2.0 誤判）
- audit P0／P1＝0、P2＝1（weknora tested_against 刻意留空）；manifest `skills-2026.10-r11` 在乾淨工作樹最後產出

---

## 2026-10-29 (ark-agent-init 2.6.0：AGENTS.md 是 Ark Agent 架構單一來源，Claude／Codex 都讀得到)

- 查證（官方文件）：**Codex** 原生讀 AGENTS.md（專案根往下每層一份、**無匯入語法**、合計上限 32 KiB；同層有 AGENTS.md 時 fallback 檔名讀不到 → **CODEX.md 無效**）；
  **Claude Code** 只讀 CLAUDE.md，但支援 `@AGENTS.md` 匯入（官方建議做法，比 symlink 好：Windows 免特權、Claude 專屬內容有地方放）
- 新增 `assets/AGENTS.md`：工具中立、自成一體 —— 這個 workspace 是什麼、**Ark Agent 五層架構**、開場與收尾、共用規範、**各工具入口**（Kiro 的 fs_write／`/context add` 只放這節）
- 新增 `assets/CLAUDE.md`：`@AGENTS.md`＋BRAIN／MEMORY 匯入的薄殼，下方只放 Claude 專屬
- `build_kiro.py`：專案根 AGENTS.md／CLAUDE.md 不存在才產（once）；子 agent 複本改為專案根那份的逐字複本；不產 CODEX.md
- SKILL.md：「多 AI CLI 入口」改寫（匯入取代 symlink、Codex 規則）；「### 2. AGENTS.md」內嵌範例改指向範本（prompt_lint P1 22 → 0、SKILL.md 908 → 831 行）
- 測試新增 6 項（自成一體＋< 32 KiB、共用段工具中立、CLAUDE.md 第一個匯入是 @AGENTS.md、不產 CODEX.md、子 agent 逐字複本、不覆寫）；反證 5 項轉紅
- 實例：kiro-cli（nana-bot）同日改成同一結構（kiro-cli `65e282a`）

> ⚠️ 本次**未重產 manifest**：audit 抓到 r10 之後他人 commit 的版號債（weknora-cli 契約變未升版 P1、team-builder／superpowers 內容變未升版、agent-cli major 無 Breaking 說明）。
> 先重產會把未升版的 hash 記成新基準、把問題洗掉 —— 交主責 nana-bot 補版號後再發列車。

---

## 2026-10-27 (ark-skills-align 2.6.0：mirror_sync 修 Windows 編碼、換行誤判、gitignore 比對)

> nana 回報（Windows 消費端對齊 aibi／aikb／aimkt／aiqa／aidev 時發現）。

- **編碼**：`export_upstream`／`check-ignore` 的 git 輸出改以 UTF-8 解碼。原本 Windows 預設 cp950，遇中文路徑 → `stdout` 為 None → `AttributeError`，plan／apply 皆中止
- **換行**：文字檔比對前 CRLF→LF；歷史比對加算 LF／CRLF 兩種版本。實測 aidev：舊版 8 個 LOCAL 全為誤報 → 新版 0
- **gitignore**：`check-ignore` 改 `-z` 位元組收送（Windows 文字模式把 `
` 轉 `
`，原本上游 `.gitignore` 判定在 Windows 從未生效）；新增消費端 `.gitignore` 判定 —— 命中者不列本地資料、**apply 時保留**
- 測試：`test_mirror_sync.py` 10 → 15（CRLF same／CRLF stale／二進位不正規化／消費端 gitignored 保留／中文路徑），Windows 不設 `PYTHONUTF8` 全過
- 說明：`references/mirror-sync.md` 判定表與 Windows 注意事項

## 2026-10-27 (遊戲製程：素材版控分層 L1～L4（佈局契約 v3.8）＋網頁遊戲上線前資安；ark-web-game 0.11.1、game-proto 1.8.0、game-prob 1.7.0、game-spec 2.8.0)

> aidev 回貢（豬來蓋福、神燈寶藏兩款實作與驗收）。

### 素材版控分層：讓 ⑦ 試玩版與 ⑧ 正式 Client 能從 git 一次重產
- **ark-game-spec 2.8.0**：佈局契約 v3.8——§1a L1 原始碼／L2 可出貨素材（定版家 `art/`，另計 < 5 MB、單檔 < 1 MB）／L3 內部參考（只登錄 `analysis/source/manifest.json` 逐檔 sha256）／L4 重產物；`game-layout.yaml` 加 `asset_layers`、`art` 額度
- **ark-game-prob 1.7.0**：ps_layout 新增 **L-ART**（art/ 只收 webp／png／ogg／m4a＋README、單檔 > 1 MB、合計 > 5 MB → error；不計入定版家 1 MB）
- **ark-game-proto 1.8.0**：`stage_build --slug` 找不到內部參考素材 → 佔位模式照常建置（`stage.yaml` 有 `bundles:` 時不產分包 release，否則必要 bundle 為空會擋下整個建置）；清冊加 `assets_mode`、不再寫各機器絕對路徑；`--require-assets`
- **ark-web-game 0.10.0**：`wg_pack_assets` 來源順序 override → --set → dir → env → generator；成品 WebP 與同名音效**直通**（出貨位元組＝git 裡的檔，兩款重打包 releaseId 不變）；`--regen`／`--export` 凍結美術成品；Docker 建置內打包、不依賴 output
- 驗收（`git archive` 乾淨目錄、沒有 output 與外部資料夾）：Client 測試 69／69、兩款打包／建置／⑦ stage_build 成功

### 網頁遊戲上線前資安（ark-web-game 0.11.0／0.11.1）
- 範本預設安全：`wg_server_init` 產的 Server 映像預設 CMD **不帶 `-dev`**（fail closed：缺 `-redis` 拒絕啟動）；client-template 正式 build **不產 source map**（`PGP_SOURCEMAP=1` 才產）
- references/delivery §6：dev（`compose.yaml`）與 release（`compose.release.yaml` 覆寫檔）分開；nginx 安全標頭 snippet＋`server_tokens off`，以及「location 有自己的 `add_header` 就不繼承 server 層標頭」的陷阱
- 決策樹加「資安」分支、守門表加資安兩列；client-template 附 `tools/sec_check.py`（唯讀稽核器：只讀設定與打包、唯讀 GET）
- 兩款實測：上線前判定由 4 FAIL、2 WARN → 0 FAIL、0 WARN

### 其他
- ark-web-game 合併上游 0.9.2（category → scaffolder）
- 測試：web-game 17、game-proto 37（12 skip）、game-prob 93、game-spec 78；audit P0／P1 = 0
- manifest `skills-2026.10-r11`

## 2026-10-27 (BRAIN.md 統一「判準＋角色」：ark-agent-init 2.5.0、bot-builder 3.2.0；docker-deploy 1.1.0 補 Node／Go)

### BRAIN.md 同名兩種內容 → 統一（Paddy 定：方案 1）
- 現況衝突：skill 範本＝**五層判準**（只能手抄）；ark_team_agent daemon 產的＝**角色知識**（無判準）；ark_bot_agent **注入卻不產** → nana-bot 手抄範本帶 leader 私有路徑上線
- **ark-agent-init 2.5.0**：`build_kiro.py` 產 BRAIN.md ＝ 判準段（`assets/steering/BRAIN.md`，移除原混入的 leader 專屬「附註」「品質護欄」）
  ＋ 角色段（新 `assets/steering/brain-roles/<role>.md`，源自 team 套件 10 個角色範本，leader 帶品質護欄；`_default.md` 待填骨架）；
  選法同 daemon（`template` → instance 名 → role 對應），私有櫃路徑依 instance 渲染，**已存在不覆寫**；`--validate` 要求 BRAIN.md
- **ark-agent-bot-builder 3.2.0**：依 agents.yaml 為根目錄與各 agent 委派 `_write_brain` 產 BRAIN.md（根目錄私有櫃以 bot 名命名）；
  移除根層 `knowledge/raw/memory-archive`（違反「根層不放 raw/」紅線，bot 套件程式早已不讀寫）→ 改建 `memory/archive/`
- 測試：init 新增 6 項（反證 10 項轉紅）、bot-builder 新增 3 項（反證 3 項轉紅）
- 🟡 套件側（協助範圍、另案）：team 角色範本補判準段，讓 daemon 直接產合併版；bot `paths.py` docstring 仍寫 `raw/memory-archive`

### ark-docker-deploy 1.1.0：補 Node／Go 範本並實機驗證
- description 宣稱支援 Python／Node／Go，實際只有 Python 範本 → 補 Node（node:22-slim multi-stage、健康檢查用內建 fetch）與 Go（golang:1.23 → alpine:3.20、靜態連結、uid 65534、busybox wget 健檢）
- 實測：Node 25 秒 healthy／227MB；Go 15 秒 healthy／13MB；`tested_against` 補三條路徑；description 補「不適用於」

### 守門
- ark-prompt-spec-validator 1.1.2：觸發詞擁有者表的複本指向已不存在的 `ark-agent-builder`／`ark-llm-cli`（bot-builder 被誤報 P1）→ 改正；
  `test_taxonomy_vocab.py` 加擁有者一致＋存在檢查（反證轉紅）
- manifest `skills-2026.10-r10`

---

## 2026-10-27 (ark-wiki-engine 3.0.4：跨平台支援 Windows)

`wiki_index.py` 原在模組頂層 `import fcntl`（POSIX-only），Windows 原生 Python 無此模組 →
載入即 `ModuleNotFoundError`，連帶 17 項測試失敗。fcntl 實際只用於 build index 的併發互斥鎖。

### 修正
- `wiki_index.py`：`import fcntl` 改為條件 import —— POSIX 用 `fcntl.flock`、Windows 用
  `msvcrt.locking`，封裝成 `_acquire_lock` / `_release_lock`，行為對等（非阻塞，取不到回 `BUILD_LOCKED`）。零第三方依賴
- `tests/test_wiki_v3.py`：鎖測試改用 `wiki_index._acquire_lock/_release_lock` 封裝，三平台皆可跑（不再直接 import fcntl）
- `SKILL.md`：新增「跨平台相容性」章節（四平台能力矩陣 + Windows 用法 + 網路磁碟限制）

### 更正認知
- **macOS 本就支援**（POSIX 有 fcntl）—— 先前「只能 Linux/WSL」的說法不精確；真正不支援的只有 Windows
- llm-wiki-agent 的 Windows runtime 走自己的 `src/skills/wiki_skills/`（無 fcntl），不受此 bug 影響；本修正針對「直接使用本 skill scripts」的情境

### 驗證
- Linux/WSL 全測試 112 passed；反證鎖有效：手動持鎖後第二個 build 回 rc=2 + BUILD_LOCKED
- 設計文件：`docs/designs/2026-10-27-wiki-engine-cross-platform.md`
- 版號 3.0.3 → 3.0.4（patch，無契約變更）

### 待辦（版本分岔）
- 🔴 上游（本次合併前）3.0.3 vs `.kiro/skills/` 複本 3.0.3（schema 1.1 vs 1.2）分岔中 —— 複本領先上游兩版，複本的 3.0.4/3.0.3 改動尚未回流上游。本次跨平台修正做在上游 3.0.1 基礎上，與複本合併時需處理版號與 schema 差異

## 2026-10-27 (ark-github-cli 1.0.0：正式定版)

- 0.x 卻 `status: active`、每次收尾都在用 → 定 **1.0.0**；CLI／stdout 契約與 0.2.3 相同，無破壞性變更（版本表註明，AL-103 通過）
- manifest `skills-2026.10-r9`

---

## 2026-10-27 (ark-skills-align 2.5.0：補實作 AL-102／103／106 ＋ tree_hash 不再吃 .pytest_cache)

- **AL-102**（P1）契約檔變了版號沒升、**AL-108**（P2，新）內容變了版號沒升、**AL-103**（P2）major 無 Breaking 說明、**AL-106**（P3）updated 早於契約 commit ——
  v2 規格（09-17）只登記代號，今天補實作；基準是 repo 內上一班 manifest，audit 要在 gen_manifest 前跑
- 🔴 修 **tree_hash 被執行期產物污染**：原本全目錄掃描，`.pytest_cache`（自帶 `.gitignore: *`）被算進去 → 先跑測試再產 manifest 就記下錯的 hash
  （r7 的 ark-agent-init 即是，乾淨 checkout 永遠對不上）。改為只算 `git ls-files -co --exclude-standard`；非 git 環境排除 `__pycache__`／`.pytest_cache`／`node_modules`，align_sync 同規則
- AL-106 降 P3 的理由：回貢流程「消費端先開發、數天後才推上游」，commit 日必晚於真正修改日（game-proto 1.7.0：10-23 開發、10-27 回貢）
- 新增 `scripts/tests/test_version_drift.py` 7 項（含污染回歸、未 commit 新檔要算進去）；反證：拿掉新邏輯 3 項轉紅
- manifest 重產 **`skills-2026.10-r8`**（乾淨 hash，取代 r7 被污染的 ark-agent-init 值）

---

## 2026-10-27 (ark-agent-init 2.4.0：AGENTS.md 落點單一權威)

來源：nana-team 標準化時 AGENTS.md 落點被人工校正兩次 → review `kiro-cli/docs/designs/ark-agent-init-agents-md-placement-improvement.md`（F-1~F-4）。
根因是套件內四處說法互相矛盾，且程式產出與人工定案相反、測試把錯誤落點鎖死。

- **A-1 單一權威**：SKILL.md 頂部一句定死「AGENTS.md 一律放 workspace 根：專案根＝SSOT、子 agent 工作目錄根＝複本、`.kiro/steering/` 永遠不放（指回根的 symlink 除外）」，
  SKILL.md 其餘 9 處、`references/defaults/README.md`、`five-layer-architecture.md` 改為引用；修正「AGENTS.md 會被 daemon 覆寫」（實為 policy `once`）
- **A-2 程式**：`build_kiro.py` 子 agent 複本改落工作目錄根（與 ark_team_agent 1.2.19 daemon `_write_root_agents_md` 落點一致），profile 片段併入同一落點；重跑不再長回 steering/
- **A-3 測試**：原斷言「子 agent steering/ 應有 AGENTS.md」是反的 → 改為斷言 steering 0 份、wd 根有複本、重跑不復發、validate 抓放錯的實體複本、接受指回根的 symlink；反證：改回舊落點 9 項轉紅
- **A-4 稽核**：新增 `scripts/audit_agents_layout.py`（只看 team.yaml 編制內 agent、訊息帶「應改放哪」、缺 team.yaml 明說跳過、認得 symlink）；`build_kiro.py --validate` 共用同一套規則（專案根缺 SSOT 不在 validate 擋：daemon 首次啟動才產）
- 順帶：`ark-web-game` 0.9.2 category `executor` → `scaffolder`（新 skill 沿用 1.1 混軸舊值，三軸測試與 audit `category-axis-mixed` 皆紅）；README 補重產

---

## 2026-10-27 (aidev 網頁遊戲與還原局優化回貢：5 個 skill 升版＋新增 ark-web-game)

來源：aidev-team-agent 2026-10-22～23 實戰（豬來蓋福、神燈寶藏網頁正式版；Go 世代 26 款還原局）。

- **ark-web-game 0.9.1（新增）**：網頁遊戲 ⑦⑧ 工程——單局結果契約、Go 網路層 wire 協定與 WsService、⑧ 抽離 SOP（game.js → Go prob.Game）、Go Server 範本（34 檔）、素材打包（WebP／ogg＋m4a／manifest）、正式 Client 範本、Docker 發佈
- **ark-game-proto 1.3.0 → 1.7.0**：引擎回放試玩（⑦-lite，`engine_trace`）、連線版 `service/wire.js`、神燈寶藏 adapter、還原局拍板包 `--no-play`、description 縮到 PL-020 限度內
- **ark-game-prob 1.4.8 → 1.6.0**：`ps_extract`／`ps_diff` 支援 hoyeah 機率表與裁決、匯入 qt-report
- **ark-game-quicktest 2.1.5 → 2.2.1**：路線 B（用 ⑧ Go Server 機率模組模擬）、路線 C（C++ 快測 → Go 移植、Go 世代線上重跑）、`references/cpp-port-sop.md`、`restore-stages-sop.md`；frontmatter 併入上游 schema 1.2 與依賴範圍
- **ark-game-spec 2.6.1 → 2.7.0**：佈局契約 v3.7
- **ark-wiki-engine 3.0.2 → 3.0.3**：`wiki_index` 舊索引目錄刪不掉（共用資料夾、同步碟）時改名，不中斷建置；新增 `test_index_no_delete.py`（無 fcntl 的平台自動跳過）

**測試**：spec 57、quicktest 31、prob 92、proto 31、web-game 14 全過；wiki-engine 在 Windows 有 17 項失敗，與上游 3.0.2 原版在同一台機器的失敗完全相同（`wiki_index.py` 用 fcntl，索引建置只能在 Linux／WSL 跑），非本次引入。audit P0／P1 = 0。

---

## 2026-10-21 (ark-docker-deploy 1.0.2：實機驗證)

- 照 SKILL.md 範本產 Python 專案（python:3.12-slim multi-stage）→ `docker compose build`／`up -d` → 35 秒內 healthy、`/api/status` 200，
  builder 階段裝的套件正確帶到 runtime → 補 `tested_against`（docker 28.3.3、docker-compose 2.39.1；**只驗 Python 路徑**）
- 實測抓到：compose 範本頂層 `version: "3.8"` 在 Compose v2 每個指令都印 obsolete 警告 → 移除，注意事項補說明
- ark-skills-align 2.4.2（metadata-schema.md 實測紀錄）；audit P2 2 → **1**（僅 weknora-cli 刻意留空）；manifest `skills-2026.10-r6`

---

## 2026-10-21 (P2 收尾：孤兒 asset、tested_against 實測紀錄)

- ark-game-quicktest 2.1.5：SKILL.md 補連 `references/quicktest-targets.template.yaml`（quicktest.yaml 範本，原本 agent 讀不到）
- ark-game-report 0.2.5：`gr_run.py --help` exit 0（CLI 契約全綠）
- ark-skills-align 2.4.1：metadata-schema.md 記 tested_against 實測證據 ——
  weknora-cli `kb-list` 對內網 WeKnora 唯讀成功，但伺服器版本查不到（system/info 403）→ **刻意留空**；
  docker-deploy 範本未獲授權實機 build → 留空。「憑空的版本比空白更糟」
- audit P2 3 → **2**（只剩上述兩個有意留空）；manifest `skills-2026.10-r5`

---

## 2026-10-21 (ark-game-report 0.2.7：結案報告照樣板版型)

- closeout HTML 改照樣板「樂奇 aidev 結案報告」（ark-html-report boardroom）：header、摘要、KPI 卡、00～10 節、階段卡、④ 觸發表（`rtp-report.gate.checks`）、⑥ 對帳表、⑦ 冒煙截圖內嵌；CSS `assets/closeout.css`（自足、不外連字型）
- 敘事走 12 個人工區 `<!-- human:<key> -->`，重產保留（舊 `human:notes` 仍讀）
- 🔴 修：⑨ 只看 review/index.html 就判完成 → 改為拍板欄全填才完成，否則「送審中」（與 ark-game-proto review_build 同規則）
- 🔴 修：⑥ 對帳把 `go-parity.json` 與分檔重複加總（HuffNPuff 56 萬 → 正確 16 萬）
- ⑩ 只放本款成效；未上線寫「上線後補」，不引用別款

---

## 2026-10-21 (ark-game-report 0.2.6：並行測試改量重疊)

- `test_query_parallel_export` 不再比總耗時（Windows 起 Python 慢時 28 秒 > 門檻 23.4 秒，但並行其實有效）；改由假 bq_export 每支寫一個起訖時間檔，驗 workers 4 時同時在跑 ≥ 3 支
- 多程序同寫一個 log 檔在 Windows 會併行掉行 → 每支一檔

---

## 2026-10-21 (佈局契約 v3.5 補充：1 MB 額度不計 html)

- ark-game-spec 2.6.1：`data_total_kb` 1 MB 額度不含 `game/`、`review/` 與 `*.html` View 軌（使用者決議，比照 `single_file_kb` 排除 html）
- ark-game-prob 1.4.8：`ps_layout` L-SIZE 新增定版家總量檢查（依上述口徑，超過 → warning），`facts.size` 多 `data_kb`／`data_limit_kb`；測試 `test_layout_data_budget_excludes_html`
- 實測 HuffNPuff：含 html 1,242 KB → 依新口徑 633 KB

---

## 2026-10-20 (佈局契約 v3.5：拍板包不與各階段產出重疊)

規格：aidev `docs/specs/2026-10-20-review-pack-dedup-spec.md`；分析：`docs/reports/review/2026-10-20-huffnpuff-review-overlap-analysis.md`。

### ark-game-proto 1.3.0（review_build）
- `publish_docs`：定版家 md 旁產同名 html（`content-src` 戳記、冪等、不覆寫他工具的成對 html）
- `clean_review`：白名單外舊檔清掉（1.2.4 起複製進來的 docs/、prob-spec.html、proto.html 與孤兒檔）
- 成品改 `../<stage>/…` 相對連結，不複製；清冊多 `links`、來源改相對 repo 路徑；結案報告不進送審包
- `--export <資料夾>` 產可帶走的完整包（拒寫 data/）；輸出 `broken_links` 檢查人工章節寫死的舊路徑

### ark-game-prob 1.4.7（ps_layout）
- L-STAMP 掃描擴到 analysis/report、spec、quicktest/qt-report、game；L-REVIEW 同時驗清冊 `links`

### ark-game-spec 2.6.0（佈局契約 v3.5）
- review/ 只放拍板書、checks/、定版家放不下的自足單檔；spec／game 允許 md 旁的 html

### ark-superpowers 1.0.3（doc_lint）
- 🔴 修：SP-001 把 frontmatter（`type: spec`、`language: zh-TW`）、章節標題、表格標題列／分隔列、粗體標籤行當成模板殘留 → **每份文件都 P0**。結構行改為豁免
- SP-002：行內 code 裡的 `{slug}` 等字面路徑不算 placeholder；測試子程序加 `-X utf8`（Windows cp950）

### 結果
HuffNPuff 拍板包 5,004 KB → 4,433 KB、與定版家重複 0、斷連結 0；ps_layout L-STAMP／L-REVIEW 0 error

## 2026-10-20 (depends_on 帶版本範圍 + AL-105／依賴環守門)

### 資料（20 個 skill、38 條依賴）
- `depends_on` 全部由字串改為 `{ name, version }`：範圍預設 `^<上游主版號>.0.0`；文件寫明最低版本的兩條用該版本
  （game-proto → game-prob `^1.4.0`、game-spec → html-report `^1.2.0`）
- **拆 ark-game-prob ⇄ ark-game-quicktest 依賴環**：game-prob 只讀 quicktest 的產出檔（qt 模式的 rtp-report），
  不呼叫其程式 → 移除 prob → quicktest；quicktest → prob（`--probspec` 呼叫 `ps_run.py`）保留
- 版號：上述 20 個升 patch；ark-skills-align 2.4.0（守門規則）

### 守門（audit_skills.py）
- 🔴 修：斷鏈檢查與反向依賴原本用 `str(ref)` 取名稱 —— 物件格式會變成 `"{'name': ...}"` 而**靜默跳過**。改用 `dep_name()`
- 補實作 **AL-105**（P0，v2 規格 AC-07 只登記代號）：上游現行版本不滿足範圍
- 新增 AL-030 依賴環（P1）、AL-031 範圍無法解析（P1）—— `semver.satisfies()` 對亂寫的範圍只回 False，不先驗語法會誤報成 P0
- 新增 `scripts/tests/test_depends_on.py`（8 項：含物件格式斷鏈回歸、P0／P1 分流、環偵測、全庫可滿足且無環）

### 結果
audit P2 41 → **3**（剩 tested_against 2、孤兒 asset 1）；manifest `skills-2026.10-r4`

---

## 2026-10-20 (分類三軸化：category × form × domain，schema 1.2)

規格：`docs/specs/2026-10-20-skill-taxonomy-three-axis-spec.md`。
1.1 把「形態」（`executor`）與「領域」（`domain`）塞進 `category`，違反 taxonomy.md 自己的
「判準是產出物而非手段」；受控詞彙 4 份複本、規格文件 3 份互相矛盾。

### 欄位（全庫 61 個 SKILL.md）
- 新增 `form`（executor 17／instruction 44）、`domain`（game 9／general 52）；`schema_version` 全部升 `"1.2"`
- `category` 移除 `executor`、`domain`，12 個依產出物重歸類：db-query／wiki-engine → pipeline；
  grafana-query／github-cli／mobile-adb → ops；game-spec／game-prob／game-report／marketing／retention-analysis → document；
  game-proto → view；game-quicktest → process
- 版號：metadata 變動 → 全部升 patch；ark-skills-align 2.3.0、ark-prompt-spec-validator 1.1.0（守門規則變更）

### 守門
- `audit_skills.py`：`FORM_CODES`／`DOMAIN_CODES`；1.2 缺 form／domain → P1，舊 schema → P3；
  category 為 executor／domain → P2 `category-axis-mixed`（AL-025~029）；舊別名 `sop` 改指 `document`（原指向已移除的 domain）
- `prompt_lint.py` PL-010、`quick_validate.py`、`backfill_metadata.py` 同步新詞彙
- 新增 `scripts/tests/test_taxonomy_vocab.py`：四份詞彙複本一致、全庫三軸齊全、舊別名不懸空

### 文件
- `references/metadata-schema.md` 為欄位唯一權威（補 schema_version 表、版號規則、status: experimental、upstream 等實際在用的欄位）
- `references/taxonomy.md` 補 form／domain 判準；`docs/skill-metadata-schema.md` 改指路頁
- README 每列顯示形態／領域；manifest 重產 `skills-2026.10-r3`

---

## 2026-10-20 (版號治理：manifest 自我參照、漏升版、列車 r2)

起點是全庫盤點：manifest 落後 SKILL.md 4 個 skill、9 個 skill 升版後仍有修改未升版、
本檔停在 09-04（一個半月未登錄）。

### 守門
- `gen_manifest.py`／`align_sync.py`：tree_hash **排除頂層 `release/`**（`HASH_EXCLUDE_DIRS`）——
  manifest 放在 `ark-skills-align/release/`，原本每次重產都讓 ark-skills-align 自己的 tree_hash 變動卻沒升版（自我參照）。兩支腳本同規則，已驗證 hash 一致、改 release/ 不影響 hash

### 補升版（升版後仍有修改的 9 個）
| skill | 版本 | 原因 |
|---|---|---|
| ark-agent-team-builder | 3.0.0 → **3.1.0** | validate_team 新檢查（a99036e）+ tested_against |
| ark-agent-team-design | 1.1.0 → **1.2.0** | gen_team 新功能（a99036e）+ r2 對齊 |
| ark-agent-role-profile | 1.3.0 → 1.3.1 | 改引用的 skill 舊名 |
| ark-superpowers | 1.0.0 → 1.0.1 | 改引用的 skill 舊名 |
| ark-prompt-spec-validator | 1.0.0 → 1.0.1 | ignore 指令被 HTML 註解尾吃掉（7e0c72c） |
| ark-agent-bot-builder | 3.1.0 → 3.1.1 | tested_against |
| ark-db-query | 3.0.0 → 3.0.1 | tested_against；category 行內註解移到獨立行（逐行解析的工具會誤讀） |
| ark-github-cli | 0.2.0 → 0.2.1 | 測試檔改唯一檔名 |
| ark-skills-align | 2.2.0 → 2.2.1 | 本次 tree_hash 修正 |

### 資料
- manifest 重產為 **`skills-2026.10-r2`**（60 個 active；experimental 的 ark-game-report 依規則不收），SKILL.md ↔ manifest 版本 0 不一致
- README 重產（`gen_readme --check` 原為紅）

### 已知未修
- `scripts/tests/test_cli_contract.py`：`ark-game-report/gr_run.py --help` 回 2（origin 既有，非本次引入）
- audit P2=41（38 個 depends_on 無版本範圍、2 個缺 tested_against、1 個孤兒 asset）
- category 混用三軸（形態／產出／領域）—— 另案出規格

### 09-05 ~ 10-20 未登錄期間的版本快照
> 本檔 09-04 後未更新；以下為各 skill 現行版本與最後一次修改，作為補登基準（逐筆沿革見 git log）。

| skill | 現行版本 | status | 09-05 後 commit 數 | 最後一次 |
|---|---|---|---:|---|
| `ark-agent-bot-builder` | 3.1.1 | active | 8 | 2026-09-18 `652f21a` feat(metadata): 補 3 個消費端型 skill 的 tested_against + 定義該欄位形狀 |
| `ark-agent-cli` | 1.0.0 | active | 4 | 2026-09-17 `8c2811b` feat(skills-align): W0 版本基底 — 52 skill semver 回填 + release m |
| `ark-agent-init` | 2.3.1 | active | 41 | 2026-10-19 `468b6d2` fix(ark-agent-init): 2.3.1 bot 根 skills/ 是 BaseSkill 插件包慣例，分 |
| `ark-agent-role-profile` | 1.3.1 | active | 10 | 2026-10-07 `2a5de92` feat(ark-game-spec): v2.0.0 五合一整併（遊戲製程 skill 7→3 Phase B） |
| `ark-agent-team-builder` | 3.1.0 | active | 24 | 2026-09-18 `652f21a` feat(metadata): 補 3 個消費端型 skill 的 tested_against + 定義該欄位形狀 |
| `ark-agent-team-design` | 1.2.0 | active | 6 | 2026-09-30 `23fd7ca` chore(ark-skills-align): 全庫版號對齊 release train r2 + 修 gen_man |
| `ark-anomaly-detector` | 1.0.0 | active | 2 | 2026-09-17 `8c2811b` feat(skills-align): W0 版本基底 — 52 skill semver 回填 + release m |
| `ark-book` | 1.1.0 | active | 2 | 2026-10-19 `6d4bcc5` feat(review): 拍板包導覽修正＋三隻小豬繪本風格（ark-game-proto 1.2.4、ark-book |
| `ark-browser-tool` | 3.0.0 | active | 2 | 2026-09-17 `8c2811b` feat(skills-align): W0 版本基底 — 52 skill semver 回填 + release m |
| `ark-chart-generator` | 1.0.0 | active | 3 | 2026-09-17 `8c2811b` feat(skills-align): W0 版本基底 — 52 skill semver 回填 + release m |
| `ark-code-review` | 1.0.0 | active | 4 | 2026-09-17 `8c2811b` feat(skills-align): W0 版本基底 — 52 skill semver 回填 + release m |
| `ark-code-spec-validator` | 1.0.0 | active | 6 | 2026-09-17 `8c2811b` feat(skills-align): W0 版本基底 — 52 skill semver 回填 + release m |
| `ark-community-cli` | 1.1.2 | active | 5 | 2026-09-29 `0abf4ee` fix(ark-community-cli): digest 跨窗 cluster_rep 加 default 回退，修 |
| `ark-cost-tracker` | 1.0.0 | active | 2 | 2026-09-17 `8c2811b` feat(skills-align): W0 版本基底 — 52 skill semver 回填 + release m |
| `ark-daily-news` | 2.1.0 | active | 3 | 2026-09-17 `8c2811b` feat(skills-align): W0 版本基底 — 52 skill semver 回填 + release m |
| `ark-dashboard-health` | 1.0.0 | active | 2 | 2026-09-17 `8c2811b` feat(skills-align): W0 版本基底 — 52 skill semver 回填 + release m |
| `ark-data-contract` | 1.0.0 | active | 2 | 2026-09-17 `8c2811b` feat(skills-align): W0 版本基底 — 52 skill semver 回填 + release m |
| `ark-db-query` | 3.0.1 | active | 10 | 2026-09-18 `652f21a` feat(metadata): 補 3 個消費端型 skill 的 tested_against + 定義該欄位形狀 |
| `ark-doc-coauthoring` | 1.0.0 | active | 3 | 2026-09-17 `8c2811b` feat(skills-align): W0 版本基底 — 52 skill semver 回填 + release m |
| `ark-docker-deploy` | 1.0.0 | active | 1 | 2026-09-17 `8c2811b` feat(skills-align): W0 版本基底 — 52 skill semver 回填 + release m |
| `ark-docx-tool` | 1.0.0 | active | 4 | 2026-09-17 `8c2811b` feat(skills-align): W0 版本基底 — 52 skill semver 回填 + release m |
| `ark-env-doctor` | 1.0.0 | active | 3 | 2026-09-17 `8c2811b` feat(skills-align): W0 版本基底 — 52 skill semver 回填 + release m |
| `ark-etl-pipeline` | 1.0.0 | active | 5 | 2026-09-17 `8c2811b` feat(skills-align): W0 版本基底 — 52 skill semver 回填 + release m |
| `ark-frontend-design` | 1.0.0 | active | 5 | 2026-09-17 `8c2811b` feat(skills-align): W0 版本基底 — 52 skill semver 回填 + release m |
| `ark-game-prob` | 1.4.4 | active | 18 | 2026-10-19 `5c6c3e6` feat(game-pipeline): 拍板書——review/ 導覽頁改用 ark-book 架構 |
| `ark-game-proto` | 1.2.5 | active | 10 | 2026-10-20 `a990c3e` feat(game-pipeline): 佈局契約 v3.4 十階段（ark-game-spec 2.5.5、ark-g |
| `ark-game-quicktest` | 2.1.2 | active | 8 | 2026-10-13 `be318fe` feat(ark-game-*): G-1 gs_run --stage publish + G-2 ARK_GAME_ |
| `ark-game-report` | 0.2.2 | experimental | 3 | 2026-10-20 `4bdd2b6` feat(ark-game-report): 0.2.2——預設快速版（只撈本機，D+7 初判）＋同期分析快取 |
| `ark-game-spec` | 2.5.5 | active | 15 | 2026-10-20 `a990c3e` feat(game-pipeline): 佈局契約 v3.4 十階段（ark-game-spec 2.5.5、ark-g |
| `ark-github-cli` | 0.2.1 | active | 2 | 2026-10-08 `81f4e5d` fix: gdd_export 擋路徑越界檔名 + 測試檔重名改唯一檔名 |
| `ark-grafana-query` | 1.0.0 | active | 1 | 2026-09-17 `7d2ff1b` feat: add ark-grafana-query skill (executor 型 Grafana 監控查詢) |
| `ark-grill-me` | 1.0.0 | active | 2 | 2026-09-17 `8c2811b` feat(skills-align): W0 版本基底 — 52 skill semver 回填 + release m |
| `ark-html-dashboard` | 1.0.0 | active | 2 | 2026-09-17 `8c2811b` feat(skills-align): W0 版本基底 — 52 skill semver 回填 + release m |
| `ark-html-report` | 1.3.0 | active | 6 | 2026-10-15 `0067f75` feat: 消費端本地修改回貢 + mirror_sync --accept-upstream |
| `ark-kpi-calculator` | 1.0.0 | active | 2 | 2026-09-17 `8c2811b` feat(skills-align): W0 版本基底 — 52 skill semver 回填 + release m |
| `ark-llm-tools` | 1.0.0 | active | 3 | 2026-09-17 `8c2811b` feat(skills-align): W0 版本基底 — 52 skill semver 回填 + release m |
| `ark-marketing` | 1.0.0 | active | 2 | 2026-09-17 `8c2811b` feat(skills-align): W0 版本基底 — 52 skill semver 回填 + release m |
| `ark-mcp-builder` | 1.0.0 | active | 6 | 2026-09-17 `8c2811b` feat(skills-align): W0 版本基底 — 52 skill semver 回填 + release m |
| `ark-md-report` | 1.0.0 | active | 6 | 2026-09-17 `8c2811b` feat(skills-align): W0 版本基底 — 52 skill semver 回填 + release m |
| `ark-mobile-adb` | 2.4.0 | active | 11 | 2026-10-15 `dba7acb` feat(ark-mobile-adb): 2.3.0 → 2.4.0 gamepack 校準資料解耦（--pack-d |
| `ark-pdf-tool` | 1.0.0 | active | 5 | 2026-09-17 `8c2811b` feat(skills-align): W0 版本基底 — 52 skill semver 回填 + release m |
| `ark-planning-with-files` | 1.0.0 | active | 2 | 2026-09-17 `8c2811b` feat(skills-align): W0 版本基底 — 52 skill semver 回填 + release m |
| `ark-pptx-tool` | 1.0.0 | active | 5 | 2026-09-17 `8c2811b` feat(skills-align): W0 版本基底 — 52 skill semver 回填 + release m |
| `ark-project-planning` | 2.0.0 | active | 3 | 2026-09-17 `8c2811b` feat(skills-align): W0 版本基底 — 52 skill semver 回填 + release m |
| `ark-prompt-spec-validator` | 1.0.1 | active | 9 | 2026-10-12 `7e0c72c` fix(prompt-spec-validator): ignore 指令被 HTML 註解尾 -- 吃掉導致失效 |
| `ark-release-notes` | 1.0.0 | active | 3 | 2026-09-17 `8c2811b` feat(skills-align): W0 版本基底 — 52 skill semver 回填 + release m |
| `ark-retention-analysis` | 1.0.0 | active | 2 | 2026-09-17 `8c2811b` feat(skills-align): W0 版本基底 — 52 skill semver 回填 + release m |
| `ark-security-audit` | 1.0.0 | active | 3 | 2026-09-17 `8c2811b` feat(skills-align): W0 版本基底 — 52 skill semver 回填 + release m |
| `ark-skill-creator` | 2.0.0 | active | 7 | 2026-09-17 `8c2811b` feat(skills-align): W0 版本基底 — 52 skill semver 回填 + release m |
| `ark-skills-align` | 2.2.1 | active | 53 | 2026-10-19 `468b6d2` fix(ark-agent-init): 2.3.1 bot 根 skills/ 是 BaseSkill 插件包慣例，分 |
| `ark-spec-executor` | 2.0.1 | active | 6 | 2026-10-16 `ae62318` feat(ark-game-spec): 2.4.0 to 2.5.0 slot-game pack 1.1 + 遊戲產 |
| `ark-superpowers` | 1.0.1 | active | 12 | 2026-10-07 `2a5de92` feat(ark-game-spec): v2.0.0 五合一整併（遊戲製程 skill 7→3 Phase B） |
| `ark-telegram-sender` | 2.0.0 | active | 2 | 2026-09-17 `8c2811b` feat(skills-align): W0 版本基底 — 52 skill semver 回填 + release m |
| `ark-test-runner` | 1.0.0 | active | 2 | 2026-09-17 `8c2811b` feat(skills-align): W0 版本基底 — 52 skill semver 回填 + release m |
| `ark-translator` | 1.0.0 | active | 2 | 2026-09-17 `8c2811b` feat(skills-align): W0 版本基底 — 52 skill semver 回填 + release m |
| `ark-uml-generator` | 1.0.0 | active | 2 | 2026-09-17 `8c2811b` feat(skills-align): W0 版本基底 — 52 skill semver 回填 + release m |
| `ark-web-scraper` | 1.0.0 | active | 4 | 2026-09-17 `8c2811b` feat(skills-align): W0 版本基底 — 52 skill semver 回填 + release m |
| `ark-webapp-generator` | 2.0.0 | active | 6 | 2026-09-17 `8c2811b` feat(skills-align): W0 版本基底 — 52 skill semver 回填 + release m |
| `ark-weknora-cli` | 1.0.1 | active | 8 | 2026-10-15 `0067f75` feat: 消費端本地修改回貢 + mirror_sync --accept-upstream |
| `ark-wiki-engine` | 3.0.1 | active | 22 | 2026-10-15 `4c4eb72` fix(ark-wiki-engine): ingest 沿用 raw frontmatter 的 title / re |
| `ark-xlsx-tool` | 1.0.0 | active | 4 | 2026-09-17 `8c2811b` feat(skills-align): W0 版本基底 — 52 skill semver 回填 + release m |
---

## 2026-09-04 (executor 分類補登記 + 兩道守門對齊)

起點是一次全庫盤點：`audit_skills.py --repo .` 回 **P1=1 / P2=3，四條全在
`ark-db-query`** —— 08-19 的 v2 executor 化改造引入了新 category 與
`schema_version: "1.1"`，但守門與規格文件都沒跟著改。

### 守門
- `audit_skills.py`：`CATEGORY_CODES` 加 `executor`；`schema_version` 檢查抽成
  `SCHEMA_VERSIONS = {"1", "1.1"}` 並改**字串比對** ——
  原本 `!= 1` 對 YAML 讀成 str 的 `"1.1"` 恆為真
- `gen_readme.py`：`SECTIONS` 登記 `executor`（不登記 db-query 會落到「⚠️ 未分類」）；
  **移除 ⑤ `presentation-content` 並重編號** —— 該值在 `audit_skills.py` 已是
  legacy 別名（P3 → `document`），這裡卻當現行分類展示且恆印「（目前無）」

### 資料
- `ark-db-query`：`outputs` 的 `json` / `jsonl/csv` → 單一 `{format: data, audience: ai}`
  （沿用既有詞彙，不放寬守門。全庫實際只用 md 44 / code 9 / html 8 / data 3）

### 文件（三處分岔，不修就會留下新的）
- `docs/skill-metadata-schema.md`：`outputs.format` 原列 `xlsx|pptx|docx` 且**缺 `data`**，
  與守門的 `OUTPUT_FORMATS` 不同 —— 照文件設會被 P2 擋下
- `README.md` 分類規格表：`processess`、`viewation-content` 兩處全域替換誤傷
- `README.md` 統計行：手寫的「60 active + 3 stubs = 63」已過期（實際 stubs=0）

### 驗收
`gen_readme.py --check` ✅（原本是紅的，stale 到 08-19 之前，db-query 定位還是 v1 描述）·
`audit_skills.py` **P0/P1/P2/P3 全 0**（rc=0）·
反證：把 `executor` 移出詞彙、`SCHEMA_VERSIONS` 縮回 `{"1"}` → 立刻回 P1×1 + P2×1

---

## 2026-08-12 (ark-skills-align W2~W5)

### 治理（W2 — schema 回填 + 觸發詞）
- 全庫 60 個 active SKILL.md 回填 `schema_version: 1` + `status: active`
- 4 個 deprecated stubs 正確跳過
- `ark-news-daily` 加 negative trigger（不適用於網頁抓取）
- `ark-grill-me` 加 negative trigger（不適用於產 spec/design/plan）
- `ark-llm-cli` / `ark-llm-tools` 加互斥邊界聲明

### 治理（W3 — 呈現引擎收編 + README 重建）
- `ark-html-report` 確認 schema_version: 1 + status: active ✅
- `ark-md-report` 確認 schema_version: 1 + status: active ✅
- `ark-news-daily` 加 `depends_on: [ark-html-report]` ✅
- `ark-html-dashboard` 對齊共享 token 系統 ✅
- `docs/report-frontmatter-standard.md` 已建立 ✅
- README.md 完整重建（60 active + 7 deprecated 分類表）

### 治理（W4 — 條件執行 D-6~D-8）
- D-6: `ark-report-template` 確認為 deprecated stub ✅
- D-7: `ark-file-export` **保留**（有獨立價值：pipeline 最後一哩寫入）+ 加邊界聲明
- D-8: `ark-cost-tracker` **保留**（有獨立資料管線：data/costs/{date}.json）

### 統計（W5）
- Active：**60**（process 9 / scaffolder 9 / pipeline 20 / view 6 / content 1 / document 8 / domain 4 / ops 3）
- Deprecated：**7**（4 有 SKILL.md + 3 stub）
- 目錄總數：**67**（+ scripts/ = 68 個子目錄）

---

## 2026-08-12 (原始變更)

### 新增
- `ark-md-report` — Content 軌報告引擎（5 類型 × frontmatter 契約 × AI 寫作規則）
  - `scripts/report_lint.py` — 契約守門驗證（275 行）
  - `scripts/report_pair.py` — MD↔HTML 漂移檢查（119 行）
  - `scripts/report_register.py` — 索引 + 日報 log（112 行）
  - `references/agent-operating-guide.md` — 三件套運作契約
- `ark-html-report` — View 軌呈現引擎（5 風格 token × 17 元件 × Chart.js）
- `ark-api-doc-sync` — FastAPI route → docs API 表格自動同步
- `ark-eval-runner` — LLM 輸出回歸評測
- `ark-ingest-guard` — 知識入庫 prompt injection 消毒
- `ark-data-contract` — 管線元件間 schema 契約驗證
- `ark-release-notes` — git log → 結構化 changelog

### 移除（deprecated stub 保留 6 個月）
- `ark-report-template` → 被 `ark-md-report` + `ark-html-report` 取代
- `ark-postmortem` → 併入 `ark-md-report` type: incident
- `ark-ai-bot-builder` → 與 `ark-agent-builder` 完全重複
- `ark-daily-decision-digest` → 廢棄
- `ark-policy-translate` → 廢棄

### 修正
- `ark-wiki-engine` — 全面優化（受控詞彙表 + ingest guard + trust 欄位 + 雙模式路由 + 三件套銜接）
- `ark-code-spec-validator` — 四段工作流鏈優化（17 任務）
  - 評分公式定義 + 比例制 + drift 加權
  - AC-ID 約定 + loop-rules.md + 方向分流
  - pipeline 狀態檔 schema
  - evals.json
- `ark-superpowers` — 15 任務優化
  - plan 模板改 executor 相容 7 欄格式
  - checker one-pager 支援 + 空白章節攔截
  - build_docs.py --slug + upgrade 指令
  - ADR 單一來源 + hooks + parity check + evals
- `ark-html-dashboard` — theme: auto/dark/light
- `ark-data-dashboard` — theme: auto + depends_on html-dashboard
- `ark-webapp-generator` — theme: auto

### 治理
- 全庫 57 個 SKILL.md 回填 `category` / `outputs` frontmatter
- 5 組觸發詞衝突加 negative trigger 聲明
- `docs/skill-metadata-schema.md` — frontmatter 擴充規格
- `docs/report-frontmatter-standard.md` — 報告類 MD 標準
- `docs/trigger-matrix.md` — 衝突解法對照表

---

## 2026-08-05~07

### 新增
- `ark-grill-me` — 實作前拷問設計（加入預設 skills）
- `ark-spec-executor` — 執行 plan.md 任務清單（加入預設 skills）

### 修正
- `ark-wiki-engine` — 全面優化（受控詞彙表 + ingest guard + trust 欄位 + 雙模式路由 + 三件套銜接）
- `ark-wiki-engine` — 本地化 7 scripts（ingest/query/lint/graph/index/build/validate）

---

## 同步指南

```bash
# 從 kiro-cli 根目錄同步到子專案
cp -r ~/kiro-cli/.kiro/skills/ark-{skill-name} your-project/.kiro/skills/

# 批量同步核心 6 skills 到所有 agent
for agent in agents/*/; do
  for skill in ark-grill-me ark-superpowers ark-spec-executor ark-code-spec-validator ark-skill-creator ark-wiki-engine; do
    rm -rf "$agent/.kiro/skills/$skill"
    cp -r ~/kiro-cli/.kiro/skills/$skill "$agent/.kiro/skills/"
  done
done

# 同步報告雙軌
cp -r ~/kiro-cli/.kiro/skills/ark-md-report your-project/.kiro/skills/
cp -r ~/kiro-cli/.kiro/skills/ark-html-report your-project/.kiro/skills/
```

### 移除已廢棄 skills

```bash
rm -rf agents/*/.kiro/skills/ark-daily-decision-digest
rm -rf agents/*/.kiro/skills/ark-policy-translate
```
