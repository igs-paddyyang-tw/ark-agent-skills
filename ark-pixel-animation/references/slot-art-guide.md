# 老虎機像素美術規範（1.3.0）

> 給「像素風老虎機」的符號、HUD、畫面清晰度用。來源：slot-bot 12-04 宙斯試做（HUD v2、符號 v2，Paddy 確認方向）＋網路整理的業界做法（見文末；**沒有正式標準**，是業界文章與工作室經驗的共識）。
> 動畫本身的規則照 SKILL.md 鐵律；本檔只管「放進老虎機之後要清楚、要分得出輕重」。

## 一、清晰度（先查渲染，再懷疑素材）

畫面糊，九成是渲染設定，不是素材。

| 項目 | Canvas 2D | PixiJS 8 |
|---|---|---|
| 裝置像素比 | `canvas.width = cssW × dpr`、`ctx.scale(dpr, dpr)` | `app.init({ resolution: Math.min(devicePixelRatio, 3), autoDensity: true })` |
| 放大不平滑 | `imageSmoothingEnabled = false`、CSS `image-rendering: pixelated` | 貼圖 `source.scaleMode = 'nearest'`、`antialias: false`、`roundPixels: true` |
| 素材 | 邏輯尺寸畫完 → 整數倍匯出（例：符號 42×42 × 3＝126），無損（PNG／lossless WebP） | 同左；不要在載入時再縮放成非整數倍 |
| 文字與數字 | 不用 `fillText`；用 5×7 bitmap 字 | HUD 數字不要用 Pixi `Text` 畫在畫布裡（見三） |

🔴 只設 `nearest` 不夠：畫布本身若以 1 倍渲染，手機（dpr 2～3）上瀏覽器會把整張畫布放大 → 一樣糊。

## 二、符號分級（一眼分高低分）

| 類別 | 規則 | 範例（宙斯 v2） |
|---|---|---|
| 高分 H1～H5 | **分級框牌**：外黑邊＋框色（左上高光、右下暗）＋底色；框色依等級 金 → 銀 → 銅；主體縮進框內（約 0.78）、補一圈黑外框 | H1 金框藍底、H2 金框紫底、H3／H4 銀框、H5 銅框 |
| 低分 A K Q J 10 9 | **不加底牌**；字約佔格子 6 成（5×7 字 × 3）、雙層陰影＋外框；同一組色系，**在深底要提亮**（暗紫字放紫底會看不見） | 青 A、淡紫 K、橘 Q、金 J、銀 10、綠 9 |
| WILD | 全幅、最亮、帶 WILD 字牌；和高分框牌不同色 | 電光藍底＋金框＋大閃電 |
| SCATTER | **形狀最不同**（放射光芒、星芒），帶 SCATTER 字 | 放射光芒＋雷雲 |

原則：
- 高分＝主題角色／物件；低分＝牌面字母（業界慣例）
- 以「大小、形狀、顏色」三者分層，不只靠顏色
- 細節少、輪廓清楚：外形比內部細節重要，細節太多在小螢幕會累
- 稀有符號（WILD、SCATTER）要在算錢之前就讓人感覺特別

## 三、HUD（操作面板）

- 面板放 DOM 疊層（畫布上方），按鈕有固定 id；跟著遊戲畫面等比縮放（`transform: translate + scale`）
- 數字用 5×7 像素字輸出 SVG（每點一個 `rect`、`shape-rendering="crispEdges"`），任何縮放都銳利；附隱藏文字給輔助工具
- 長數字自動縮點（每點 5 → 最小 2 px），不要截斷
- 版面（直式 720 寬）：左餘額框、中間大 SPIN 鍵（像素圓）、右押注框＋−／＋；下排 AUTO（STOP）、快速；WIN 列；空白鍵＝轉
- 邊框用 box-shadow 疊出像素階梯邊（不用圓角、不用模糊陰影）

## 四、驗收清單

| # | 檢查 | 做法 |
|---|---|---|
| 1 | 高解析不糊 | 用 `deviceScaleFactor` 2、3 截遊戲畫面（Playwright），放大看邊緣 |
| 2 | 剪影可辨 | 每個符號塗成實心黑影排一列，高分之間、低分之間都要分得出 |
| 3 | 一眼分高低 | 一覽圖（WILD、SCATTER、H1～H5、低分）並排，看分級是否明顯 |
| 4 | 實際格子大小 | 在遊戲內、轉動中、和其他符號並排時看，不只看大圖 |
| 5 | 色盤 | 匯出圖只用色盤色（`verify_pixel.py` 的色盤檢查） |
| 6 | 對比 | 低分字在盤面底色上看得清（深底配亮字） |

## 五、來源（網路，業界文章）

- LinkedIn Ilya Vasilyev〈Why Slot Symbols Are Designed Differently for Different Platforms〉—— 在格子大小、動態、並排時檢查；灰階與剪影
- AAA Game Art Studio〈slot game art〉—— 高分角色／物件、低分 A K Q J
- Creativepool〈Slot machine design principles every creative designer should know〉—— 細節太多造成疲勞
- Inkration〈The Art of Game Art〉—— 形狀語言、高對比、乾淨外框是必要條件
- Nagarro〈Evolution of art & visual experience in slot games〉—— 以大小與剪影建立層級
