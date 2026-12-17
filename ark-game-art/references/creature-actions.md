# creature-actions.md — 魚機生物 × 動作對照（1.5.0）

> 12-17 Paddy TG：「現在補魚拉霸魚種，還需要哪些動作搭配不同生物」→ 選 3（全部配方＋AI 狀態列範例）。
> 配方都在 `recipes/fish.json`（21 個狀態）；全部狀態實跑效果：`examples/gallery/creature-states.png`。

## 一、依生物選狀態

| 生物 | 移動（循環） | 反應 | 死亡 | 備註 |
|---|---|---|---|---|
| 小魚 | `swim` | `hit` | `death` | 一槍就死，不必 `dying` |
| 中、大魚（鯊、旗魚） | `swim`＋`turn` | `hit`、`dying` | `death_big`（翻肚後爆光） | 大魚死亡要看得到過程 |
| 海龜 | `paddle` | `hit`、`dying` | `death` | 慢、擺幅大 |
| 水母、章魚、魷魚 | `pulse` | `hit`、`dying` | `death` | 收縮後往上竄，不左右擺 |
| 魟魚 | `flap` | `hit`、`dying` | `death_big` | 上下拍翅 |
| 蟹、龍蝦、蝦 | `crab_walk` | `hit` | `death` | 素材**朝上**（俯視）；橫走＝左右平移 |
| 功能蟹（炸彈／鑽頭／雷射／轉輪） | `crab_walk` | `hit`、`charge` | `trigger`（取代 death） | 被打死 → `charge` 蓄力 → `trigger` 爆光消失 |
| Boss（龍、覺醒王） | `swim` 或 `pulse` | `boss_hit`（只閃白不後退）、`rage`、`dying` | `death_big` | `enter` 登場、`attack` 技能、`awaken` 覺醒 |
| 史萊姆 | `pulse` | `hit` | `death` | `split` 分裂：結束後 client 換成兩隻小史萊姆（server 建魚） |

**所有生物共用的狀態**（對應 fish-bot 已有技能）：

| 狀態 | 效果 | 技能 |
|---|---|---|
| `freeze` | 泛藍、停住、微閃 | 冰凍 |
| `shock` | 泛黃、高頻抖動 | 雷電、閃電連鎖（麻痺） |
| `burn` | 泛橘閃爍 | 烈焰風暴 |

鎖定準星是 UI，不做在魚身上。

## 二、指令（一隻生物一份圖集）

```bash
GA=.ark/skills/ark-game-art        # 舊佈局 .kiro/skills/ark-game-art
R="--recipes $GA/recipes/fish.json"
COMMON=freeze,shock,burn
python3 $GA/scripts/art_run.py nemo.png  --run runs/nemo  --name nemo  --size 128 --states swim,hit,death,$COMMON $R
python3 $GA/scripts/art_run.py shark.png --run runs/shark --name shark --size 192 --states swim,turn,hit,dying,death_big,$COMMON $R
python3 $GA/scripts/art_run.py crab.png  --run runs/crab  --name crab  --size 128 --states crab_walk,hit,charge,trigger,$COMMON $R
python3 $GA/scripts/art_run.py jelly.png --run runs/jelly --name jelly --size 128 --states pulse,hit,dying,death,$COMMON $R
python3 $GA/scripts/art_run.py dragon.png --run runs/dragon --name dragon --size 256 \
  --states enter,swim,attack,boss_hit,rage,awaken,dying,death_big,$COMMON $R --variant awake:hue=-40:sat=1.2
```

有游動連續圖時（svg `--strip`、AI 狀態列）：切格做移動，其餘用 `--derive` 從第 1 格衍生，合成一份：
`art_run.py SHARK-strip.png --states swim:4 --derive turn,hit,dying,death_big,freeze,shock,burn $R`。

## 三、client 切換規則

| 情況 | 播放 |
|---|---|
| 平常 | 移動狀態循環（`swim`／`pulse`／`flap`／`paddle`／`crab_walk`） |
| 中彈 | 播一次 `hit`（Boss 用 `boss_hit`），回到移動 |
| 血量低（例 < 20%） | `dying` 循環取代移動 |
| 技能命中 | `freeze`／`shock`／`burn` 循環，持續時間由 server 決定，結束回移動 |
| 轉向 | `turn` 播到第 4 格（最窄）時 `scale.x *= -1`，播完回移動 |
| 死亡 | `death`／`death_big`；功能蟹播 `charge` 數拍再 `trigger` |
| Boss 覺醒 | `awaken` 播完換 `awake` 變體圖集（同動畫名） |
| 史萊姆分裂 | `split` 播完移除本體，換 server 建的兩隻 |

## 四、部件各自動 → AI 狀態列

配方只做整體變形；蟹腳交替、觸手捲動、尾鰭 S 形擺要靠影像模型。`art_prompt.py` 1.5.0 起認得生物動作
`swim`／`crab_walk`／`pulse`／`flap`／`paddle`（`crab_walk` 自動改俯視提詞）：

```bash
python3 $GA/scripts/art_prompt.py crab.png --run runs/crab-ai --name crab --states crab_walk:6 \
  --style "cute chibi cartoon, bold dark outline, soft cel shading" --facing up
# 影像模型：ref/base.png＋guides/crab_walk.png 當參考圖、prompts/crab_walk.txt 當提詞 → 存 raw/crab_walk.png
python3 $GA/scripts/art_run.py --from-raw runs/crab-ai
```

範例（Q 版素材表的紅蟹 `q_p2r05c2`、章魚 `q_p1r10c1`）：`examples/expected/ai-row-creatures/`
（提詞 `crab_walk.txt`／`pulse.txt`、版面導引圖 `guide-*.png`、`*-request.json`）。
影像模型那一步本 skill 不代跑；產回來後一樣去背、切格、QA。

## 判準

1. **蟹類一律朝上**：`crab_walk` 的 `dx` 是畫面左右＝蟹的橫向；素材朝右會變成「往前後走」。
2. **共用格子會被大位移撐大**：`trigger`、`death_big`、`split`、`attack` 會讓 `manifest.cell` 變大；trim 打包後圖集不受影響，client 版面以 anchor 為準。
3. **小魚別塞太多狀態**：每個狀態都進圖集，小魚只要 `swim,hit,death`＋共用三個。
4. `awaken` 只做「變身過程」；覺醒後的長相用 `--variant` 換色，不要另做一套動畫名。
