#!/usr/bin/env python3
"""一張圖＋動作 → 像素動畫全套（1.4.0；對齊 ark-svg-animation 1.6.0 pixi_anim）。Pillow＋numpy；PixiJS 檢查另需 playwright。

來源二選一：
  --image my.png   使用者自有的圖（透明底較好）→ 縮到邏輯高度、量化成固定色盤
  --demo wild      內建原創像素符號（wild／coin／gem），不需要任何圖
動作（--motion）：win 中獎（亮框閃爍＋繞圈星點＋上跳 1px）／pulse 呼吸（亮框粗細）／bounce 跳動（整數位移）／flip 翻面（逐欄最近取樣）。
  全部整數像素、只用色盤色，循環最後一格接得回第一格。

產物（--out DIR）：
  frames/*.png、spritesheet.png＋spritesheet.json（PixiJS，邏輯像素、scaleMode nearest）、anim.svg、storyboard.svg、
  preview.html（window.__pixel 契約，可給 verify_pixel.py）、_contact_sheet.png   ← 沿用 sheet_export.export_all
  assetpack/<name>{tps}/*.png   丟進 AssetPack 專案即自動打圖集（官方免費）
  demo.html                     PixiJS v8 AnimatedSprite 示範（nearest、整數倍放大；--pixi 給本機 pixi.min.js 會複製旁邊，沒給用 CDN）
  manifest.json

用法：
  python3 pixel_anim.py --demo wild --motion win --out out/wild [--height 32] [--frames 8] [--fps 10] [--pixi pixi.min.js]
  python3 pixel_anim.py --image sym.png --motion bounce --out out/sym [--colors 16]
  python3 pixel_anim.py --check out/wild [--pixi pixi.min.js]
exit：0 通過、1 檢查未過、2 參數錯或缺件（Pillow／numpy；--pixi 檢查缺 playwright）
"""
import argparse, json, math, pathlib, shutil, sys
try:
    import numpy as np
    from PIL import Image
except ImportError as e:  # 缺件 → exit 2；--help 不需要
    if not {"-h", "--help"} & set(sys.argv[1:]):
        print(f'缺少套件：{e.name}（pip install Pillow numpy）', file=sys.stderr); sys.exit(2)
sys.path.insert(0, str(pathlib.Path(__file__).parent))
import sheet_export as px

VERSION = '1.4.0'
MOTIONS = ('win', 'pulse', 'bounce', 'flip')
MAX_TEXTURE = 4096          # 圖集每邊上限（手機 GPU 常見 4096；超過整張會變黑——svg 1.6.0 實測）
PIXI_CDN = 'https://cdn.jsdelivr.net/npm/pixi.js@8.6.6/dist/pixi.min.js'
GLOW, SPARK = '#fff6a0', '#ffffff'

# ── 內建原創像素符號（字元圖：. 透明、數字＝色盤索引）──────────────────────────
DEMOS = {
    'coin': (['#5a3b00', '#b8860b', '#ffd23f', '#fff1a8'], [
        '.....000000.....', '...0011111100...', '..012222222210..', '.01223332222210.', '.01232222222210.',
        '0122322112222210', '0122221221222210', '0122221221222210', '0122221221222210', '0122221221222210',
        '0122222112222210', '.01222222222210.', '.01222222222210.', '..012222222210..', '...0011111100...', '.....000000.....']),
    'gem': (['#0b3d2e', '#1f8a5b', '#3ddc84', '#b9ffd9'], [
        '....00000000....', '...0332222220...', '..033222222220..', '.0000000000000..', '.0332211222110..',
        '..03221122210...', '...032112210....', '....0321210.....', '.....03210......', '......020.......', '.......0........']),
}


FONT5 = {   # 5 列像素字（只收示範用到的字）
    'W': ['1...1', '1...1', '1.1.1', '1.1.1', '.1.1.'], 'I': ['111', '.1.', '.1.', '.1.', '111'],
    'L': ['1...', '1...', '1...', '1...', '1111'], 'D': ['111.', '1..1', '1..1', '1..1', '111.'],
}


def wild_rows():
    """WILD 盾牌：外框 0、上半亮紫 2、下半深紫 1、橫幅 0 底＋金字 3（陰影 4）、左上高光 5。程式產生，字一定讀得出來。"""
    W, H = 27, 28; g = [['.'] * W for _ in range(H)]
    def half(y):            # 盾牌半寬：上段直、下段收成尖
        return 13 if y < 16 else max(0, 13 - (y - 15))
    for y in range(H):
        hw = half(y)
        for x in range(13 - hw, 14 + hw):
            edge = x in (13 - hw, 13 + hw) or y == 0 or (y == H - 1) or half(y + 1 if y + 1 < H else y) < hw and abs(x - 13) > half(y + 1 if y + 1 < H else y)
            g[y][x] = '0' if edge else ('2' if y < 9 else '1')
    for x in (3, 4): g[2][x] = '5'
    g[3][3] = '5'
    for y in range(9, 18):                              # 橫幅（比盾牌寬一點）
        for x in range(0, W): g[y][x] = '0'
    word, x = 'WILD', 4
    for ch in word:
        for dy, row in enumerate(FONT5[ch]):
            for dx, v in enumerate(row):
                if v == '1': g[11 + dy][x + dx] = '3'; (g[12 + dy].__setitem__(x + dx + 1, '4') if g[12 + dy][x + dx + 1] == '0' else None)
        x += len(FONT5[ch][0]) + 1
    return [''.join(r) for r in g]


DEMOS['wild'] = (['#2a0f3d', '#6a2bb0', '#9b5de5', '#ffd23f', '#b8860b', '#ffffff'], wild_rows())


def demo_source(name):
    pal, rows = DEMOS[name]
    w = max(len(r) for r in rows)
    fr = np.full((len(rows), w), -1, dtype=np.int16)
    for y, r in enumerate(rows):
        for x, ch in enumerate(r):
            if ch != '.': fr[y, x] = int(ch)
    return fr, list(pal)


def image_source(path, height, colors):
    """自有圖 → 邏輯像素索引陣列（-1 透明）＋色盤。只縮放與量化，不描形。"""
    im = Image.open(path).convert('RGBA')
    bbox = im.getchannel('A').point(lambda a: 255 if a > 24 else 0).getbbox() or (0, 0, *im.size)
    im = im.crop(bbox)
    w = max(1, round(im.width * height / im.height))
    small = im.resize((w, height), Image.BOX)
    alpha = np.array(small.getchannel('A')) > 128
    q = small.convert('RGB').quantize(colors=colors, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE)
    idx = np.array(q, dtype=np.int16)
    raw = q.getpalette()[:colors * 3]
    pal = ['#%02x%02x%02x' % tuple(raw[i:i + 3]) for i in range(0, len(raw), 3)]
    idx[~alpha] = -1
    used = sorted({int(v) for v in np.unique(idx) if v >= 0})
    remap = {u: i for i, u in enumerate(used)}
    out = np.full(idx.shape, -1, dtype=np.int16)
    for u, i in remap.items(): out[idx == u] = i
    return out, [pal[u] for u in used]


def outline(mask):
    """mask 外圍一圈（4 鄰）"""
    m = np.pad(mask, 1)
    ring = (m[:-2, 1:-1] | m[2:, 1:-1] | m[1:-1, :-2] | m[1:-1, 2:]) & ~mask
    return ring


def motion_frames(src, pal, motion='win', count=8):
    """回傳 (frames, pal2)。frames：list[np.ndarray(H,W) int16]，畫布四邊留邊，全部整數像素、只用色盤色。"""
    if motion not in MOTIONS: raise ValueError(f'motion 只能是 {"／".join(MOTIONS)}')
    h, w = src.shape; p = max(3, h // 5); H, W = h + p * 2, w + p * 2
    pal2 = list(pal) + [GLOW, SPARK]; G, S = len(pal), len(pal) + 1
    n = max(2, count); frames = []
    for i in range(n):
        t = i / n; fr = np.full((H, W), -1, dtype=np.int16)
        if motion == 'flip':
            c = math.cos(t * 2 * math.pi); sw = max(2, round(w * abs(c))); x0 = p + (w - sw) // 2
            cols = ((np.arange(sw) + 0.5) * w / sw).astype(int)          # 取每段中心欄（邊緣欄多半透明，側面會變空白）
            if c < 0: cols = cols[::-1]
            fr[p:p + h, x0:x0 + sw] = src[:, cols]
        else:
            dy = 0
            if motion == 'bounce': dy = -round(abs(math.sin(t * math.pi)) * (p - 1))
            if motion == 'win': dy = -1 if math.sin(t * 2 * math.pi) > 0.5 else 0
            fr[p + dy:p + dy + h, p:p + w] = src
            mask = fr >= 0
            if motion == 'pulse' or motion == 'win':
                rings = 1 + (1 if math.sin(t * 2 * math.pi) > 0 else 0) if motion == 'pulse' else (1 if i % 2 == 0 else 0)
                m = mask.copy()
                for _ in range(rings):
                    r = outline(m); fr[r] = G; m = m | r
            if motion == 'win':
                cy, cx, rad = H / 2, W / 2, max(h, w) / 2 + p * 0.6
                for k in range(4):
                    a = (k / 4 + t / 4) * 2 * math.pi
                    y, x = round(cy + math.sin(a) * rad), round(cx + math.cos(a) * rad)
                    for dy2, dx2 in ((0, 0), (-1, 0), (1, 0), (0, -1), (0, 1)):
                        yy, xx = y + dy2, x + dx2
                        if 0 <= yy < H and 0 <= xx < W: fr[yy, xx] = S
        frames.append(fr)
    return frames, pal2


def demo_html(fps, scale, pixi_src):
    return f'''<!doctype html><html lang="zh-Hant"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>pixel · AnimatedSprite</title>
<style>html,body{{margin:0;height:100%;background:#0b0b10;color:#fff;font:14px sans-serif}}#info{{position:fixed;left:8px;top:8px;opacity:.8}}</style>
<script src="{pixi_src}"></script></head><body><div id="info">像素 · {fps} fps（PixiJS v8 AnimatedSprite、nearest、整數 {scale} 倍；點畫面暫停／播放）</div><script>
(async () => {{
  PIXI.TextureStyle.defaultOptions.scaleMode = 'nearest';          // 像素一定要 nearest，否則放大會糊
  const app = new PIXI.Application();
  await app.init({{ resizeTo: window, background: '#0b0b10', antialias: false, roundPixels: true }});
  document.body.appendChild(app.canvas);
  PIXI.Assets.setPreferences({{ preferWorkers: false }});
  const sheet = await PIXI.Assets.load('spritesheet.json');
  const name = Object.keys(sheet.animations)[0];
  const anim = new PIXI.AnimatedSprite(sheet.animations[name]);
  anim.anchor.set(0.5); anim.animationSpeed = {fps} / 60; anim.scale.set({scale}); anim.play();
  const place = () => anim.position.set(Math.round(app.screen.width / 2), Math.round(app.screen.height / 2));
  place(); app.renderer.on('resize', place); app.stage.addChild(anim);
  app.canvas.addEventListener('pointerdown', () => (anim.playing ? anim.stop() : anim.play()));
  window.__pixiAnim = {{ frames: anim.totalFrames }};
  document.getElementById('info').textContent += ' ✅ ' + anim.totalFrames + ' 格';
}})().catch((e) => {{ document.getElementById('info').textContent = '❌ ' + e; window.__pixiAnim = {{ error: String(e) }}; }});
</script></body></html>
'''


def build(out, frames, pal, motion, name, fps, scale, pixi=None, source='demo'):
    out = pathlib.Path(out)
    for d in ('frames', 'assetpack'): shutil.rmtree(out / d, ignore_errors=True)
    checks = px.export_all(frames, pal, fps, out, name=name, sheet_cols=min(len(frames), 8))
    pack = out / 'assetpack' / f'{name}{{tps}}'; pack.mkdir(parents=True, exist_ok=True)
    files = sorted(p.name for p in (out / 'frames').glob('*.png'))
    for f in files: shutil.copyfile(out / 'frames' / f, pack / f)
    pixi_src = PIXI_CDN
    if pixi: shutil.copyfile(pixi, out / 'pixi.min.js'); pixi_src = 'pixi.min.js'
    (out / 'demo.html').write_text(demo_html(fps, scale, pixi_src), encoding='utf-8')
    H, W = frames[0].shape
    manifest = {'version': VERSION, 'source': source, 'name': name, 'motion': motion, 'frames': len(frames), 'fps': fps, 'size': [W, H],
                'display_scale': scale, 'palette': pal, 'sheet': 'spritesheet.json', 'files': [f'frames/{f}' for f in files],
                'assetpack': f'assetpack/{name}{{tps}}/', 'pixi': pixi_src, 'checks': checks}
    (out / 'manifest.json').write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    return manifest


def check(out):
    """圖集＝JSON、每邊 ≤ 4096、只用色盤色、逐格齊全且非空白、相鄰格有變化、AssetPack 資料夾齊全"""
    out = pathlib.Path(out); mp = out / 'manifest.json'
    if not mp.exists(): return [f'{out} 沒有 manifest.json —— 範圍是空的，不是通過']
    m = json.loads(mp.read_text(encoding='utf-8')); j = json.loads((out / m['sheet']).read_text(encoding='utf-8'))
    p = []; img = Image.open(out / j['meta']['image'])
    if img.size != (j['meta']['size']['w'], j['meta']['size']['h']): p.append(f'圖集 PNG {img.size} ≠ JSON {j["meta"]["size"]} → 重產')
    if max(img.size) > MAX_TEXTURE: p.append(f'圖集 {img.size} 超過 {MAX_TEXTURE}（手機 GPU 上整張會變黑）→ 減格數或分多張')
    pal = {tuple(int(c[i:i + 2], 16) for i in (1, 3, 5)) for c in m['palette']}
    prev, same = None, 0
    for f in m['files']:
        fp = out / f
        if not fp.exists(): p.append(f'缺逐格 PNG {f} → 重產'); continue
        a = np.array(Image.open(fp).convert('RGBA'))
        if a.shape[1] != m['size'][0] or a.shape[0] != m['size'][1]: p.append(f'{f}：尺寸 ≠ {m["size"]}')
        vis = a[a[..., 3] > 0][:, :3]
        if len(vis) < 4: p.append(f'{f} 是空白格')
        bad = {tuple(c) for c in np.unique(vis, axis=0)} - pal if len(vis) else set()
        if bad: p.append(f'{f}：色盤外顏色 {len(bad)} 種（像素動畫只能用色盤色）')
        if prev is not None and np.array_equal(prev, a): same += 1
        prev = a
        if not (out / m['assetpack'] / pathlib.Path(f).name).exists(): p.append(f'AssetPack 資料夾缺 {pathlib.Path(f).name}')
    if len(m['files']) > 1 and same == len(m['files']) - 1: p.append('每一格都一樣 → 動作沒有作用（檢查 --motion）')
    if len(j['animations'].get(m['name'], [])) != m['frames']: p.append(f'animations.{m["name"]} 格數 ≠ manifest')
    return p


def pixi_parse(out, pixi):
    """用真的 PixiJS 在 headless Chromium 解析 spritesheet.json（只驗 JSON 讀得懂、格數對）"""
    from playwright.sync_api import sync_playwright
    import os
    out = pathlib.Path(out); j = json.loads((out / 'spritesheet.json').read_text(encoding='utf-8'))
    with sync_playwright() as pw:
        b = pw.chromium.launch(executable_path=os.environ.get('ARK_PIXEL_CHROMIUM') or None, args=['--use-angle=swiftshader', '--enable-unsafe-swiftshader'])
        pg = b.new_page(); pg.add_script_tag(path=str(pixi))
        r = pg.evaluate('''async (j) => { const src = new PIXI.TextureSource({ width: j.meta.size.w, height: j.meta.size.h });
          const s = new PIXI.Spritesheet(new PIXI.Texture({ source: src }), j); await s.parse();
          return { textures: Object.keys(s.textures).length, anims: Object.fromEntries(Object.entries(s.animations).map(([k, v]) => [k, v.length])) }; }''', j)
        b.close()
    p = []
    if r['textures'] != len(j['frames']): p.append(f'PixiJS 解析出 {r["textures"]} 格 ≠ JSON {len(j["frames"])} 格')
    for k, v in j['animations'].items():
        if r['anims'].get(k) != len(v): p.append(f'PixiJS animations.{k} {r["anims"].get(k)} 格 ≠ JSON {len(v)} 格')
    return p


def main(argv=None):
    ap = argparse.ArgumentParser(description='一張圖＋動作 → 像素動畫（PixiJS 圖集＋AnimatedSprite 示範）')
    src = ap.add_mutually_exclusive_group()
    src.add_argument('--image'); src.add_argument('--demo', choices=sorted(DEMOS)); src.add_argument('--check')
    ap.add_argument('--out'); ap.add_argument('--motion', choices=MOTIONS, default='win')
    ap.add_argument('--frames', type=int, default=8); ap.add_argument('--fps', type=int, default=10)
    ap.add_argument('--height', type=int, default=32); ap.add_argument('--colors', type=int, default=16)
    ap.add_argument('--scale', type=int, default=6, help='示範頁整數放大倍率'); ap.add_argument('--name')
    ap.add_argument('--pixi', help='本機 pixi.min.js（複製到示範頁旁；--check 時用它解析）')
    a = ap.parse_args(argv)
    if a.check:
        probs = check(a.check)
        if not probs and a.pixi:
            try: probs = pixi_parse(a.check, a.pixi)
            except ImportError: print('缺少 playwright —— PixiJS 解析檢查無法執行（不是通過）', file=sys.stderr); return 2
            if not probs: print('PixiJS Spritesheet.parse：讀進')
        for x in probs: print('❌', x)
        print(f'{len(probs)} 項問題' if probs else f'✅ {a.check} 通過'); return 1 if probs else 0
    if not a.out or not (a.image or a.demo): ap.print_usage(sys.stderr); return 2
    if a.demo: base, pal = demo_source(a.demo); name = a.name or f'sym_{a.demo}'
    else:
        base, pal = image_source(a.image, a.height, min(max(a.colors, 2), 48)); name = a.name or pathlib.Path(a.image).stem
    name = ''.join(ch if ch.isalnum() or ch in '-_' else '_' for ch in name)
    frames, pal2 = motion_frames(base, pal, a.motion, a.frames)
    m = build(a.out, frames, pal2, a.motion, name, a.fps, a.scale, a.pixi, 'demo:' + a.demo if a.demo else 'image')
    print(f'✅ {name}：{a.motion} {m["frames"]} 格 {m["size"][0]}×{m["size"][1]}（邏輯像素）→ {a.out}（demo.html、spritesheet.json、{m["assetpack"]}）')
    return 0


if __name__ == '__main__':
    sys.exit(main())
