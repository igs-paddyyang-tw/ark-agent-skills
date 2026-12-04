# 老虎機向量美術規範（1.4.0）

> 給用 gamekit 產老虎機符號、UI 的使用方：怎麼排出「一眼分高低分、手機不糊」的盤面。來源：slot-bot 12-04 宙斯試做（Paddy 確認方向）＋網路整理的業界做法（見文末；**沒有正式標準**）。
> 像素風的同一套規範見 `ark-pixel-animation/references/slot-art-guide.md`。

## 一、符號分級 → gamekit 對應

| 類別 | 規則 | gamekit |
|---|---|---|
| 高分 H1～H5 | 分級框牌，框材質依等級 金 → 銀 → 銅；主體在框內、外框加粗 | `frame`（`level` 3／2／1＝金／銀／銅）＋ `icon`（`plate`）或題材專屬圖；同一款**底板形狀一致** |
| 低分 A K Q J 10 9 | 字小一號、不搶高分；同一組色系；深底用亮字 | `royal`（**不給 `plate`**，或整組同一淡底板 `plateColor`） |
| WILD | 最亮、全幅、帶字 | `badge`（`type: 'wild'`），色與高分框不同 |
| SCATTER | 形狀最不同 | `badge`（`type: 'scatter'`，`shape` 用 `circle`／`diamond` 與高分區隔） |

原則（業界共識）：高分＝主題角色／物件、低分＝牌面字母；大小、形狀、顏色三者一起分層；外形比內部細節重要；稀有符號要先讓人感覺特別。

## 二、手機不糊（PixiJS 使用方）

- `app.init({ resolution: Math.min(devicePixelRatio, 3), autoDensity: true })`；沒有這兩個，dpr 2～3 的手機上整張畫布被瀏覽器放大 → 向量圖轉的貼圖、`Text` 全糊
- 轉貼圖時以「顯示尺寸 × resolution」產（`sheet.mjs --scale`），不要小貼圖再放大
- `flat` profile 給 `Graphics.svg()` 直接畫：縮放不失真，適合 HUD 圖示與按鈕
- HUD 數字：放 DOM 疊層、用向量字形（`glyphs.mjs`）轉 path 的 SVG，或像素字 SVG；不用 Pixi `Text` 畫在畫布裡

## 三、HUD 版面（直式 720 寬，參考魚機 HUD v3）

左餘額框｜中間大 SPIN 圓鈕（`button` `icon: 'spin'`）｜右押注框＋−／＋；下排 AUTO、快速；WIN 列（`info_bar`）；按鈕固定 id 給 e2e；跟遊戲畫面等比縮放。

## 四、驗收清單

| # | 檢查 | 做法 |
|---|---|---|
| 1 | 高解析不糊 | Playwright `deviceScaleFactor` 2、3 截遊戲畫面 |
| 2 | 剪影可辨 | 每個符號塗成實心黑影並排，高分之間、低分之間都分得出 |
| 3 | 一眼分高低 | WILD、SCATTER、H1～H5、低分一覽圖並排 |
| 4 | 實際格子大小 | 遊戲內、轉動中、並排時看 |
| 5 | 守門 | `verify_svg.mjs`（確定性、體積、flat 規則）照常要過 |

## 五、來源（網路，業界文章）

- LinkedIn Ilya Vasilyev〈Why Slot Symbols Are Designed Differently for Different Platforms〉
- AAA Game Art Studio〈slot game art〉
- Creativepool〈Slot machine design principles every creative designer should know〉
- Inkration〈The Art of Game Art〉
- Nagarro〈Evolution of art & visual experience in slot games〉
