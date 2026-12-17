# prompts.md — 產素材給本 skill 用的提詞集（1.3.0）

> 產圖交給你手上任何影像模型；本 skill 只處理產出來的圖。英文提詞出圖較穩。
> 規則：一律**純色底、角色不重疊、不要文字與陰影**；不要求「仿某款遊戲」，只描述畫風。

## P-1 重出純綠底（已有一張背景很複雜的素材表）

```
Same cute chibi fish sprite sheet, identical characters and layout, on a flat pure green background (#00FF00),
no bubbles, no coral, no light rays, no shadows, each fish separated by clear empty space, no overlap, no text.
```
12-16 實測：Paddy 的 Q 版魚種表從海底版重出成綠底版，`art_split` 切出 112 隻、全部 QA pass。

## P-2 新的 Q 版魚種表

```
A sprite sheet of cute chibi sea creatures for a casual fishing game: {N} species × {M} color variants in a grid,
big eyes, rounded bodies, thick dark outline, soft cel shading, all facing right, flat pure green background (#00FF00),
each creature separated by clear empty space, no overlap, no shadows, no text.
```
`{N}` 例：clownfish, butterflyfish, flounder, pufferfish, sea turtle, jellyfish, shrimp, octopus, shark, sawfish, tuna, crab, lobster。

## P-3 單一角色立繪（走 still 路徑衍生狀態）

```
One cute chibi {creature}, full body, facing right, centered, thick dark outline, soft cel shading,
flat pure green background (#00FF00), no shadow, no text.
```

## P-4 新姿勢（AI 狀態列）

不要手寫——用 `art_prompt.py` 產參考圖、版面導引圖與提詞（見 `ai-row-workflow.md`）。

## P-5 整台換美術主題（老虎機／魚機：符號、框、標題、背景、砲台、UI、命中特效、Bonus）

見 `theme-swap-prompts.md`（模板＋共同規則）與 `../examples/prompts/fishslot-zeus.txt`、`fishslot-rabbit.txt`（實際用過的全文）。
重點：數字一律由程式寫、框的上緣留給標題、命中特效中間要鏤空。

## P-6 現有魚種表換畫風（依遊戲現有造型重畫，1.6.1）

手上已有一套魚種（向量或點陣），要整批換成另一種畫風、又要切回來能一隻對一隻：**先產參考圖、再下提詞**。

1. **參考圖兩版**：同一張格子圖，一版**純綠底、無字**（附給影像模型）、一版**淺底加編號與名稱**（給人對照）。每張 12～16 隻（4 欄），太多模型會漏畫或換順序
2. **朝向先定好**：魚類側面頭朝右；蟹、水母、章魚、墨魚俯視頭朝上（`creature-actions.md`）—— 遊戲若是俯視朝上，換圖後 client 旋轉差 90°
3. **提詞＝共用畫風段＋每格一句**：共用段寫畫風、版面照參考圖、純綠底、不要文字；每格一句寫「哪種生物＋主色＋招牌特徵」，順序照參考圖由左到右、由上到下
4. **一定要加不透明句**：`Every creature fully opaque: no translucent or see-through parts, no outer glow, no aura, no light effects.`（水母傘蓋、光暈、電光會讓綠底透進去，見 `q-sheet-workflow.md` 判準 6）
5. 產回來照 `q-sheet-workflow.md`：`art_split` → 依列欄對回魚名 → 每隻 `art_run`

全文範例（60 隻、4 張表、日本動漫風）：`../examples/prompts/fish-anime-60.txt`；成果：`../examples/gallery/fish-anime-60.jpg`。

## 底色怎麼選

| 角色主色 | 底色 |
|---|---|
| 一般 | 綠 `#00FF00` |
| 角色本身大片亮綠 | 洋紅 `#FF00FF` |
| 自己的向量圖（ark-svg-animation） | **透明底**，不要用任何色底（`from-vector.md`） |
| 角色是暗綠、黃綠（海龜、迦納魚） | 照用綠 `#00FF00`：和正綠差很多，去背保得住（1.6.1 實測） |
| 角色半透明或會發光（水母、電光、火焰） | 換底色也救不了 —— **提詞要求不透明、不發光**，特效交給 client |
