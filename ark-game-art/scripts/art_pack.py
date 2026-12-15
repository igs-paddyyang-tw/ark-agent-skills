#!/usr/bin/env python3
"""art_pack.py — 逐格 PNG → PixiJS 圖集（png＋json）＋ manifest ＋ AssetPack 資料夾 ＋ 離線預覽頁

Usage:
    python art_pack.py <frames_dir> --out <atlas_dir> [--name <id>] [--padding 2] [--max 4096]
                       [--fps idle=8,walk=10] [--loop idle,walk] [--no-trim] [--no-preview] [--no-assetpack]

產物（與 ark-svg-animation pixi_anim 同一種圖集格式，ark-web-game 可直接收）：
    <id>.png ＋ <id>.json     TexturePacker hash 格式：frames{}、animations.<state>[]、meta；每格帶 anchor
    manifest.json             來源、key、格子、各狀態 frames/fps/loop、atlas sha256（重產比對用）
    assetpack/<id>{tps}/      同一批逐格 PNG，整個資料夾丟進 AssetPack 的 raw-assets/ 由它重打（多解析度）
    preview.html              零外部請求的 Canvas 預覽：切狀態、調 fps、深／淺／棋盤底看邊緣殘色

排版：每格裁掉透明邊再排（trimmed＋spriteSourceSize，PixiJS 會照原格子與 anchor 還原位置；--no-trim 關閉）；\n    單邊超過 --max → exit 2（改小素材或拆角色，不自動縮圖）
exit：0 成功；2 無格可打包或超過上限
"""
import sys

if __name__ == "__main__" and ({"-h", "--help"} & set(sys.argv[1:]) or len(sys.argv) < 2):
    print(__doc__ or "")
    raise SystemExit(0)

import base64
import math
import shutil
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import _art  # noqa: E402

PREVIEW = """<!DOCTYPE html><html lang="zh-TW"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>__NAME__ 圖集預覽</title><style>
body{margin:0;font:14px/1.5 system-ui,sans-serif;background:#1c1d22;color:#e8e8ea;display:flex;flex-direction:column;align-items:center;gap:12px;padding:16px}
.bar{display:flex;flex-wrap:wrap;gap:6px;justify-content:center}button{font:inherit;padding:6px 12px;border:1px solid #555;background:#2a2c33;color:inherit;border-radius:6px;cursor:pointer}
button.on{background:#e8e8ea;color:#1c1d22;border-color:#e8e8ea}canvas{image-rendering:__RENDER__;border:1px solid #444;max-width:92vw}
small{color:#9a9ba3}input{vertical-align:middle}</style></head><body>
<div class="bar" id="states"></div><canvas id="c"></canvas>
<div class="bar"><label>fps <input id="fps" type="range" min="1" max="30"> <span id="fv"></span></label>
<button data-bg="checker" class="on">棋盤</button><button data-bg="#101014">深</button><button data-bg="#ffffff">淺</button><button data-bg="__KEY__">key 色</button><button id="pp">暫停</button></div>
<small>__NAME__ · 格子 __CW__×__CH__ · 圖集 __AW__×__AH__ · 換成 key 色底看有沒有殘邊</small>
<script>
const J=__JSON__, M=__MANIFEST__, img=new Image(); img.src="__DATA__";
const c=document.getElementById('c'), g=c.getContext('2d'), Z=Math.max(1,Math.floor(Math.min(480/M.cell[0],480/M.cell[1])));
c.width=M.cell[0]*Z; c.height=M.cell[1]*Z; g.imageSmoothingEnabled=__SMOOTH__;
let st=Object.keys(J.animations)[0], i=0, bg='checker', run=true, acc=0, last=0, fps=M.states[st].fps;
const fpsEl=document.getElementById('fps'), fv=document.getElementById('fv');
function setState(s){st=s;i=0;fps=M.states[s].fps;fpsEl.value=fps;fv.textContent=fps;[...document.querySelectorAll('#states button')].forEach(b=>b.classList.toggle('on',b.textContent.startsWith(s+' ')))}
for(const s of Object.keys(J.animations)){const b=document.createElement('button');b.textContent=s+' ×'+J.animations[s].length;b.onclick=()=>setState(s);document.getElementById('states').appendChild(b)}
fpsEl.oninput=()=>{fps=+fpsEl.value;fv.textContent=fps};
document.querySelectorAll('[data-bg]').forEach(b=>b.onclick=()=>{bg=b.dataset.bg;document.querySelectorAll('[data-bg]').forEach(x=>x.classList.toggle('on',x===b))});
document.getElementById('pp').onclick=e=>{run=!run;e.target.textContent=run?'暫停':'播放'};
function draw(){if(bg==='checker'){for(let y=0;y<c.height;y+=12)for(let x=0;x<c.width;x+=12){g.fillStyle=((x+y)/12)%2?'#cfcfcf':'#f4f4f4';g.fillRect(x,y,12,12)}}else{g.fillStyle=bg;g.fillRect(0,0,c.width,c.height)}
 const F=J.frames[J.animations[st][i]],f=F.frame,s=F.spriteSourceSize;g.drawImage(img,f.x,f.y,f.w,f.h,s.x*Z,s.y*Z,f.w*Z,f.h*Z)}
function tick(t){const dt=t-last;last=t;if(run){acc+=dt;const step=1000/fps;while(acc>=step){acc-=step;const n=J.animations[st].length;i=M.states[st].loop?(i+1)%n:(i+1>=n?0:i+1)}}draw();requestAnimationFrame(tick)}
img.onload=()=>{setState(st);document.title='✅ '+document.title;requestAnimationFrame(tick)};
</script></body></html>"""


def run(frames_dir, out_dir, name=None, padding=2, max_side=4096, fps=None, loop=None, preview=True, assetpack=True, trim=True) -> dict:
    frames_dir, out_dir = Path(frames_dir), Path(out_dir)
    meta = _art.read_json(frames_dir / "frames.json")
    if not meta or not meta.get("states"):
        raise ValueError(f"{frames_dir} 沒有 frames.json 或沒有任何狀態")
    name = name or meta["name"]
    cw, ch = meta["cell"]
    items = [(st, fn) for st, info in meta["states"].items() for fn in info["files"]]
    total = len(items)
    anchor = meta.get("anchor", {"x": 0.5, "y": 1.0})
    cells, boxes = [], []
    for st, fn in items:
        cell = _art.load_rgba(frames_dir / st / fn)
        if cell.shape[:2] != (ch, cw):
            raise ValueError(f"{st}/{fn} 尺寸 {cell.shape[1]}×{cell.shape[0]} 與格子 {cw}×{ch} 不符（frames 目錄被混用？重跑 slice/derive）")
        bb = (_art.alpha_bbox(cell, 0) or (0, 0, 1, 1)) if trim else (0, 0, cw, ch)
        cells.append(cell); boxes.append(bb)
    # shelf 排版：高的先放；寬度取「總面積開根號」附近，讓圖集接近正方
    sizes = [(b[2] - b[0], b[3] - b[1]) for b in boxes]
    area = sum((w + padding) * (h + padding) for w, h in sizes)
    width = min(max_side, max(max(w for w, _ in sizes) + padding * 2, math.ceil(math.sqrt(area) * 1.08)))
    pos = [None] * total
    x = y = padding
    shelf_h = 0
    for i in sorted(range(total), key=lambda i: (-sizes[i][1], i)):
        w, h = sizes[i]
        if x + w + padding > width:
            x, y, shelf_h = padding, y + shelf_h + padding, 0
        pos[i] = (x, y); x += w + padding; shelf_h = max(shelf_h, h)
    aw, ah = width, y + shelf_h + padding
    if aw > max_side or ah > max_side:
        raise ValueError(f"圖集 {aw}×{ah} 超過 {max_side}（{total} 格）；請用 --size 縮小素材、減少狀態，或拆成多個圖集")
    atlas = np.zeros((ah, aw, 4), dtype=np.uint8)
    frames_json, anims = {}, {}
    for i, (st, fn) in enumerate(items):
        b, (x, y), (w, h) = boxes[i], pos[i], sizes[i]
        atlas[y:y + h, x:x + w] = cells[i][b[1]:b[3], b[0]:b[2]]
        key = Path(fn).stem
        frames_json[key] = {"frame": {"x": x, "y": y, "w": w, "h": h}, "rotated": False, "trimmed": (w, h) != (cw, ch),
                            "spriteSourceSize": {"x": b[0], "y": b[1], "w": w, "h": h}, "sourceSize": {"w": cw, "h": ch}, "anchor": anchor}
        anims.setdefault(st, []).append(key)
    out_dir.mkdir(parents=True, exist_ok=True)
    _art.save_rgba(atlas, out_dir / f"{name}.png")
    sheet = {"frames": frames_json, "animations": anims,
             "meta": {"app": "ark-game-art", "version": _art.VERSION, "image": f"{name}.png", "format": "RGBA8888", "size": {"w": aw, "h": ah}, "scale": "1"}}
    _art.write_json(out_dir / f"{name}.json", sheet)

    fps, loop = fps or {}, loop
    states = {}
    for st, info in meta["states"].items():
        states[st] = {"frames": info["frames"], "fps": int(fps.get(st, info.get("fps", 10))),
                      "loop": (st in loop) if loop is not None else bool(info.get("loop", st in ("idle", "walk", "run", "bob", "fly", "swim"))),
                      **({"derived": True} if info.get("derived") else {})}
    manifest = {"name": name, "generator": f"ark-game-art {_art.VERSION}", "source": meta.get("source"), "variant_of": meta.get("variant_of"),
                "key": meta.get("key"), "cell": [cw, ch], "anchor": anchor, "pixel": bool(meta.get("pixel", False)),
                "atlas": {"image": f"{name}.png", "data": f"{name}.json", "size": [aw, ah], "sha256": _art.sha256_file(out_dir / f"{name}.png")},
                "states": states, "files": [f"{name}.png", f"{name}.json", "manifest.json"]}
    if assetpack:
        ap = out_dir / "assetpack" / f"{name}{{tps}}"
        if ap.exists():
            shutil.rmtree(ap)
        ap.mkdir(parents=True)
        for st, fn in items:
            shutil.copy2(frames_dir / st / fn, ap / fn)
        manifest["files"].append(f"assetpack/{name}{{tps}}/")
    if preview:
        data = "data:image/png;base64," + base64.b64encode((out_dir / f"{name}.png").read_bytes()).decode()
        import json as _json
        html = (PREVIEW.replace("__JSON__", _json.dumps(sheet, ensure_ascii=False)).replace("__MANIFEST__", _json.dumps(manifest, ensure_ascii=False))
                .replace("__DATA__", data).replace("__NAME__", name).replace("__CW__", str(cw)).replace("__CH__", str(ch))
                .replace("__AW__", str(aw)).replace("__AH__", str(ah)).replace("__KEY__", manifest["key"] or "#00FF00")
                .replace("__RENDER__", "pixelated" if manifest["pixel"] else "auto").replace("__SMOOTH__", "false" if manifest["pixel"] else "true"))
        (out_dir / "preview.html").write_text(html, encoding="utf-8")
        manifest["files"].append("preview.html")
    _art.write_json(out_dir / "manifest.json", manifest)
    return manifest


def main() -> int:
    a = sys.argv[1:]
    opt = lambda n, d=None: a[a.index(n) + 1] if n in a else d
    fps = {k: int(v) for k, v in (p.split("=") for p in opt("--fps", "").split(",") if p)}
    try:
        m = run(a[0], opt("--out", "atlas"), opt("--name"), int(opt("--padding", 2)), int(opt("--max", 4096)), fps,
                opt("--loop").split(",") if "--loop" in a else None, "--no-preview" not in a, "--no-assetpack" not in a, "--no-trim" not in a)
    except (ValueError, FileNotFoundError) as e:
        print(f"❌ {e}")
        return 2
    print(f"✅ 圖集 {m['name']}.png {m['atlas']['size'][0]}×{m['atlas']['size'][1]}，" + "、".join(f"{k}×{v['frames']}@{v['fps']}" for k, v in m["states"].items()) + f" → {opt('--out', 'atlas')}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
