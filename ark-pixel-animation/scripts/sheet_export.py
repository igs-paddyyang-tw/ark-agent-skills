#!/usr/bin/env python3
"""像素影格輸出器（圖檔軌用，1.2）。
輸入：frames = list[np.ndarray(H,W) int16]，值是色盤索引，-1 = 透明；pal = list['#rrggbb']。
輸出：frames/*.png、spritesheet.png + spritesheet.json（PixiJS 可直接載入）、
      anim.svg（純向量、逐像素相同）、storyboard.svg、preview.html（符合 window.__pixel 契約）、_contact_sheet.png。
"""
import json, pathlib, sys
try:
    import numpy as np
    from PIL import Image, ImageDraw
except ImportError:  # 函式庫：缺件時由呼叫端（storyboard_to_pixel.py）報 exit 2；--help 不需要
    np = Image = ImageDraw = None

def hex2rgb(h):
    h = h.lstrip('#'); return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))

def to_rgba(fr, pal):
    lut = np.array([hex2rgb(c) + (255,) for c in pal] + [(0, 0, 0, 0)], dtype=np.uint8)
    return Image.fromarray(lut[np.where(fr < 0, len(pal), fr)], 'RGBA')

def frame_paths(fr):
    """每個顏色一條 path；同列相鄰同色像素合併成一段。回傳 {色盤索引: d 字串}"""
    out = {}
    H, W = fr.shape
    for y in range(H):
        row = fr[y]; x = 0
        while x < W:
            c = int(row[x])
            if c < 0: x += 1; continue
            x0 = x
            while x < W and row[x] == c: x += 1
            out.setdefault(c, []).append(f'M{x0} {y}h{x - x0}v1h{x0 - x}z')
    return {c: ''.join(v) for c, v in out.items()}

def paths_to_frame(paths, shape):
    """把 path 解回索引格，用來驗證 SVG 與影格逐像素相同"""
    import re
    fr = np.full(shape, -1, dtype=np.int16)
    for c, d in paths.items():
        for x0, y, w in re.findall(r'M(\d+) (\d+)h(\d+)v1h-?\d+z', d):
            fr[int(y), int(x0):int(x0) + int(w)] = c
    return fr

def _svg_frame(fr, pal):
    return ''.join(f'<path fill="{pal[c]}" d="{d}"/>' for c, d in sorted(frame_paths(fr).items()))

def write_anim_svg(frames, pal, fps, path, scale=8):
    H, W = frames[0].shape; n = len(frames); dur = n / fps
    kt = ';'.join(f'{j / n:.6g}' for j in range(n))
    g = []
    for i, fr in enumerate(frames):
        vals = ';'.join('inline' if j == i else 'none' for j in range(n))
        g.append(f'<g display="{"inline" if i == 0 else "none"}">'
                 f'<animate attributeName="display" values="{vals}" keyTimes="{kt}" calcMode="discrete" '
                 f'dur="{dur:.6g}s" repeatCount="indefinite"/>{_svg_frame(fr, pal)}</g>')
    svg = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W * scale}" height="{H * scale}" '
           f'shape-rendering="crispEdges">{"".join(g)}</svg>')
    pathlib.Path(path).write_text(svg, encoding='utf-8'); return len(svg)

def write_storyboard_svg(frames, pal, path, cols=None, scale=4, gap=2):
    H, W = frames[0].shape; n = len(frames); cols = cols or min(n, 4); rows = -(-n // cols)
    TW, TH = cols * (W + gap) + gap, rows * (H + gap) + gap
    g = ''.join(f'<g transform="translate({gap + (i % cols) * (W + gap)} {gap + (i // cols) * (H + gap)})">{_svg_frame(fr, pal)}</g>'
                for i, fr in enumerate(frames))
    svg = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {TW} {TH}" width="{TW * scale}" height="{TH * scale}" '
           f'shape-rendering="crispEdges">{g}</svg>')
    pathlib.Path(path).write_text(svg, encoding='utf-8')

def write_spritesheet(frames, pal, out, name, fps, cols=None):
    """PixiJS / TexturePacker JSON-hash 格式；影格之間不留邊，座標全為整數"""
    H, W = frames[0].shape; n = len(frames); cols = cols or min(n, 8); rows = -(-n // cols)
    sheet = Image.new('RGBA', (cols * W, rows * H), (0, 0, 0, 0)); meta = {}; names = []
    for i, fr in enumerate(frames):
        x, y = (i % cols) * W, (i // cols) * H
        sheet.paste(to_rgba(fr, pal), (x, y)); k = f'{name}_{i + 1:02d}.png'; names.append(k)
        meta[k] = {'frame': {'x': x, 'y': y, 'w': W, 'h': H}, 'rotated': False, 'trimmed': False,
                   'spriteSourceSize': {'x': 0, 'y': 0, 'w': W, 'h': H}, 'sourceSize': {'w': W, 'h': H}}
    sheet.save(out / 'spritesheet.png')
    (out / 'spritesheet.json').write_text(json.dumps({
        'frames': meta, 'animations': {name: names},
        'meta': {'app': 'ark-pixel-animation', 'schema': 'ark.pixel_frames.v1', 'image': 'spritesheet.png', 'format': 'RGBA8888', 'size': {'w': sheet.width, 'h': sheet.height},
                 'scale': '1', 'fps': fps, 'palette': pal, 'scaleMode': 'nearest'}}, ensure_ascii=False, indent=1))

_A = '0123456789abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ'
def write_preview_html(frames, pal, fps, path, bg, name='loop', title='Pixel Animation'):
    """單檔預覽頁，沿用 template.html 的 window.__pixel 契約，可直接給 verify_pixel.py 驗收。
    bg：背景色（hex）。會放在色盤索引 0，影格索引整體 +1。"""
    assert len(pal) < len(_A), '色盤太大'
    H, W = frames[0].shape; full = [bg] + list(pal)
    rows = [[''.join('.' if v < 0 else _A[v + 1] for v in r) for r in fr.tolist()] for fr in frames]
    html = f'''<!doctype html>
<html lang="zh-Hant"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{title}</title>
<style>html,body{{margin:0;height:100%;background:{bg};display:grid;place-items:center;overflow:hidden}}
canvas{{image-rendering:pixelated;image-rendering:crisp-edges;display:block}}</style></head>
<body><canvas id="c"></canvas>
<script>
const W={W},H={H},FPS={fps},PAL={json.dumps(full)},A="{_A}";
const FRAMES={json.dumps(rows, separators=(',', ':'))};
const DURATION=FRAMES.length/FPS,STATES=[{{name:{json.dumps(name)},dur:DURATION}}];
const cv=document.getElementById('c'),ctx=cv.getContext('2d',{{alpha:false}});
cv.width=W;cv.height=H;ctx.imageSmoothingEnabled=false;
const Q=new URLSearchParams(location.search),I=Math.floor;
const SCALE=+Q.get('scale')||Math.max(1,I(Math.min(innerWidth/W,innerHeight/H)));
cv.style.width=W*SCALE+'px';cv.style.height=H*SCALE+'px';
function renderAt(t){{
  t=((t%DURATION)+DURATION)%DURATION;const f=Math.min(FRAMES.length-1,I(t*FPS+1e-9)),fr=FRAMES[f];
  ctx.fillStyle=PAL[0];ctx.fillRect(0,0,W,H);
  for(let y=0;y<H;y++){{const r=fr[y];for(let x=0;x<W;){{const ch=r[x];let x0=x;while(x<W&&r[x]===ch)x++;
    if(ch!=='.'){{ctx.fillStyle=PAL[A.indexOf(ch)];ctx.fillRect(x0,y,x-x0,1);}}}}}}
  return {{t:f/FPS,frame:f,state:STATES[0].name}};
}}
let paused=Q.has('t'),start=performance.now(),last=-1;
function loop(now){{if(!paused){{const t=((now-start)/1000)%DURATION,f=I(t*FPS);if(f!==last){{last=f;renderAt(t);}}}}requestAnimationFrame(loop);}}
renderAt(paused?+Q.get('t'):0);requestAnimationFrame(loop);
window.__pixel={{W,H,FPS,DURATION,PAL,SCALE,STATES:STATES.map(s=>s.name),renderAt,
  pause(){{paused=true;}},play(){{paused=false;start=performance.now();}},
  pixels(){{return Array.from(ctx.getImageData(0,0,W,H).data);}}}};
</script></body></html>
'''
    pathlib.Path(path).write_text(html, encoding='utf-8')

def write_contact_sheet(frames, pal, path, bg, scale=4, cols=None, labels=None):
    H, W = frames[0].shape; n = len(frames); cols = cols or min(n, 4); rows = -(-n // cols)
    cw, ch = W * scale, H * scale
    sheet = Image.new('RGB', (cols * (cw + 8) + 8, rows * (ch + 22) + 8), (20, 20, 28)); d = ImageDraw.Draw(sheet)
    for i, fr in enumerate(frames):
        x = 8 + (i % cols) * (cw + 8); y = 8 + (i // cols) * (ch + 22)
        tile = Image.new('RGBA', (W, H), hex2rgb(bg) + (255,)); tile.alpha_composite(to_rgba(fr, pal))
        sheet.paste(tile.resize((cw, ch), Image.NEAREST).convert('RGB'), (x, y + 14))
        d.text((x, y), labels[i] if labels else f'f{i + 1}', fill=(230, 230, 230))
    sheet.save(path)

def export_all(frames, pal, fps, out, name='loop', bg='#0b0b10', sheet_cols=None):
    """一次寫出全部產物並做自我檢查，回傳 checks dict"""
    out = pathlib.Path(out); (out / 'frames').mkdir(parents=True, exist_ok=True)
    for i, fr in enumerate(frames): to_rgba(fr, pal).save(out / 'frames' / f'{name}_{i + 1:02d}.png')
    write_spritesheet(frames, pal, out, name, fps, sheet_cols)
    svg_bytes = write_anim_svg(frames, pal, fps, out / 'anim.svg')
    write_storyboard_svg(frames, pal, out / 'storyboard.svg', cols=sheet_cols and min(sheet_cols, 4))
    write_preview_html(frames, pal, fps, out / 'preview.html', bg, name)
    write_contact_sheet(frames, pal, out / '_contact_sheet.png', bg)
    used = sorted({int(v) for fr in frames for v in np.unique(fr) if v >= 0})
    same = [i + 1 for i in range(len(frames)) if np.array_equal(frames[i], frames[(i + 1) % len(frames)])]
    seam = float(np.mean(frames[-1] != frames[0])); step = [float(np.mean(frames[i] != frames[i + 1])) for i in range(len(frames) - 1)]
    return {
        'svg_roundtrip_exact': all(np.array_equal(paths_to_frame(frame_paths(fr), fr.shape), fr) for fr in frames),
        'colors_used': len(used), 'palette': len(pal), 'in_palette': all(0 <= u < len(pal) for u in used),
        'identical_neighbors': same, 'seam_diff': round(seam, 4), 'median_step_diff': round(float(np.median(step)) if step else 0, 4),
        'svg_bytes': svg_bytes,
        'sheet_size': list(Image.open(out / 'spritesheet.png').size),   # 1.4.0：每邊要 ≤ 4096（手機 GPU 上限；超過整張變黑）
    }


if __name__ == "__main__":
    # 函式庫模組（由 storyboard_to_pixel.py 匯入），單獨執行只印說明
    print(__doc__)
    sys.exit(0 if {"-h", "--help"} & set(sys.argv[1:]) else 2)
