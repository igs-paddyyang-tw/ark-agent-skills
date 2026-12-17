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

## 底色怎麼選

| 角色主色 | 底色 |
|---|---|
| 一般 | 綠 `#00FF00` |
| 角色本身大片亮綠 | 洋紅 `#FF00FF` |
| 自己的向量圖（ark-svg-animation） | **透明底**，不要用任何色底（`from-vector.md`） |
