# pixijs-usage.md — 在 PixiJS v8 播放本 skill 的圖集

圖集是 TexturePacker hash 格式，與 ark-svg-animation `pixi_anim` 的產物同一種；v8 內建 `AnimatedSprite`，不需額外 runtime。

## 載入與播放

```js
import { Assets, AnimatedSprite } from 'pixi.js';

const sheet = await Assets.load('kitsu.json');           // kitsu.png 放同目錄
const man   = await (await fetch('manifest.json')).json();

const hero = new AnimatedSprite(sheet.animations.idle);   // anchor 已寫在每格（腳底中線），不用再設
play('idle');
app.stage.addChild(hero);

function play(state, onDone) {
  const s = man.states[state];
  hero.textures = sheet.animations[state];
  hero.animationSpeed = s.fps / 60;                       // fps ÷ 60
  hero.loop = s.loop;
  hero.onComplete = s.loop ? null : () => (onDone ? onDone() : play('idle'));
  hero.gotoAndPlay(0);
}
// 受擊：play('hurt')；攻擊：play('attack')；死亡：play('death', () => hero.destroy())
```

- **面向左**：`hero.scale.x = -1`（anchor 在中線，鏡射不會位移）；不用另產一套左向圖
- **trim**：格子四周的透明邊在圖集裡被裁掉了，PixiJS 會依 `spriteSourceSize`／`sourceSize` 還原——所以各格位置、腳底線都不變；自己寫 Canvas 繪製時要照 `preview.html` 那樣加回偏移
- **像素風**（manifest.pixel=true）：`sheet.textureSource.scaleMode = 'nearest'`，並用整數倍 scale
- **手機不糊**：素材用 `--size` 產成「顯示高度 × 2」，顯示時 `hero.scale.set(0.5)`；不要把小圖放大
- **換色變體**：各變體是獨立圖集（atlas-ice/ice.json），動畫名相同，切換只換 `sheet`

## 併進專案資產管線

| 做法 | 怎麼接 |
|---|---|
| 直接用 | 把 `<id>.png`、`<id>.json`、`manifest.json` 放進 client 的 assets，`Assets.load` |
| AssetPack（官方免費） | 把 `assetpack/<id>{tps}/` 整個資料夾放進 `raw-assets/`，`npx assetpack`；它重打圖集、出多解析度。此時 fps／loop 仍讀本 skill 的 manifest |
| ark-web-game | 圖集成品放 `data/slot/<slug>/art/`（L2，進 git），`assets.yaml` 登錄；要可重產就把 `art_run.py` 包成 `.py` generator 給 `wg_pack_assets` |

## 用真的 PixiJS 驗（選用）

```bash
python scripts/art_pixi_check.py <atlas_dir> --pixi node_modules/pixi.js/dist/pixi.min.js --shot check.png
```
以 headless Chromium 載入 pixi.min.js，`new Spritesheet(...).parse()` 後比對格數、`texture.orig`（trim 還原）、`defaultAnchor`。
