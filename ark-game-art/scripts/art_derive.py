#!/usr/bin/env python3
"""art_derive.py — 一張去背立繪 → 多狀態逐格動畫（決定性，零 AI、零費用）

Usage:
    python art_derive.py <cut.png> --out <frames_dir> --name <id>
                         [--states idle,hurt,attack,jump,death] [--facing right|left] [--pixel]
                         [--recipes my.json] [--pad 2] [--size N] [--list]

內建狀態（--list 列出；參數見 references/derive-recipes.md）：
    idle   呼吸（擠壓伸展，腳底不動）        8 格 8fps  循環
    bob    漂浮上下                          8 格 8fps  循環
    hurt   受擊（閃白＋後退抖動＋泛紅）      4 格 12fps 單次
    attack 攻擊（蓄力後仰→前衝→收招）        6 格 12fps 單次
    jump   跳躍（下蹲→拉長騰空→落地擠壓）    8 格 12fps 單次
    death  倒下（後仰旋轉＋褪色＋淡出）      8 格 10fps 單次
規則：
    同輸入同參數 → 輸出逐位元組相同；所有格子同尺寸、同地面線（anchor 0.5,1.0）
    --size N：先把主體最長邊縮到 N px 再衍生（遊戲內實際顯示大小 × 裝置像素比 2；格子會因前衝／倒下而比主體寬）
    --pixel：像素風素材用最近鄰縮放，不產生半透明糊邊
    --recipes：JSON 覆寫或新增狀態（每格一組 sx,sy,dx,dy,rot,flash,tint,alpha,desat）
    只做「整體變形」：部件各自動（揮手、擺尾）做不到——那要 AI 狀態列（art_prompt.py）或骨架動畫

exit：0 成功；2 輸入無主體或狀態名未知
"""
import sys

if __name__ == "__main__" and ({"-h", "--help"} & set(sys.argv[1:]) or len(sys.argv) < 2):
    print(__doc__ or "")
    raise SystemExit(0)

import math
from pathlib import Path

import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
import _art  # noqa: E402

TAU = math.tau


def _loop(n, fn):
    return [fn(i / n) for i in range(n)]


# 每格：sx,sy 以腳底中線為原點縮放；dx 以身寬為單位（正=面向方向）；dy 以身高為單位（正=向上）；
# rot 度（正=向後仰）；flash 0~1 閃白；tint [r,g,b,量]；alpha 0~1；desat 0~1
RECIPES = {
    "idle": {"fps": 8, "loop": True, "frames": _loop(8, lambda t: {"sy": 1 + 0.030 * math.sin(TAU * t), "sx": 1 - 0.018 * math.sin(TAU * t)})},
    "bob": {"fps": 8, "loop": True, "frames": _loop(8, lambda t: {"dy": 0.07 * (0.5 - 0.5 * math.cos(TAU * t)), "sy": 1 + 0.012 * math.sin(TAU * t)})},
    "hurt": {"fps": 12, "loop": False, "frames": [
        {"flash": 0.85, "dx": -0.06, "sx": 0.94, "sy": 1.03},
        {"flash": 0.35, "dx": -0.11, "tint": [255, 60, 60, 0.30], "sx": 0.96},
        {"dx": -0.05, "tint": [255, 60, 60, 0.18]},
        {"dx": 0.0}]},
    "attack": {"fps": 12, "loop": False, "frames": [
        {"dx": -0.08, "sx": 0.95, "sy": 1.04, "rot": 4},
        {"dx": 0.16, "sx": 1.10, "sy": 0.95, "rot": -5},
        {"dx": 0.32, "sx": 1.14, "sy": 0.93, "rot": -7},
        {"dx": 0.30, "sx": 1.04, "sy": 0.98, "rot": -3},
        {"dx": 0.14, "sx": 1.0, "sy": 1.0},
        {"dx": 0.0}]},
    "jump": {"fps": 12, "loop": False, "frames": [
        {"sx": 1.12, "sy": 0.86},
        {"sx": 0.93, "sy": 1.10, "dy": 0.22},
        {"sx": 0.96, "sy": 1.06, "dy": 0.48},
        {"sx": 1.0, "sy": 1.0, "dy": 0.58},
        {"sx": 0.98, "sy": 1.03, "dy": 0.44},
        {"sx": 0.95, "sy": 1.08, "dy": 0.18},
        {"sx": 1.14, "sy": 0.84},
        {"sx": 1.0, "sy": 1.0}]},
    "death": {"fps": 10, "loop": False, "frames": [
        {"flash": 0.6, "rot": 6},
        {"rot": 18, "desat": 0.2},
        {"rot": 36, "desat": 0.4, "dy": 0.02},
        {"rot": 58, "desat": 0.6},
        {"rot": 76, "desat": 0.8, "alpha": 0.9},
        {"rot": 86, "desat": 1.0, "alpha": 0.65},
        {"rot": 88, "desat": 1.0, "alpha": 0.35},
        {"rot": 88, "desat": 1.0, "alpha": 0.12}]},
}


def render_crop(base: Image.Image, p: dict, facing: int, pixel: bool, canvas: int, pivot: tuple[int, int]) -> tuple[np.ndarray, tuple[int, int]]:
    """回傳（有內容的那一塊像素, 它在畫布上的左上角 x,y）：調色只算這一塊，不算整張畫布。"""
    w, h = base.size
    sx, sy = p.get("sx", 1.0), p.get("sy", 1.0)
    nw, nh = max(1, round(w * sx)), max(1, round(h * sy))
    rs = Image.NEAREST if pixel else Image.LANCZOS
    spr = base.resize((nw, nh), rs) if (nw, nh) != (w, h) else base
    layer = Image.new("RGBA", (canvas, canvas), (0, 0, 0, 0))
    px, py = pivot
    layer.paste(spr, (px - nw // 2, py - nh))
    rot = p.get("rot", 0.0)
    if rot:
        layer = layer.rotate(rot * facing, resample=Image.NEAREST if pixel else Image.BICUBIC, center=(px, py))
        bb = layer.getbbox()          # 繞腳底轉會有一半沉到地面下：把最低點拉回地面線
        if bb and bb[3] != py:
            grounded = Image.new("RGBA", (canvas, canvas), (0, 0, 0, 0))
            grounded.paste(layer, (0, py - bb[3]))
            layer = grounded
    dx, dy = round(p.get("dx", 0.0) * w * facing), round(p.get("dy", 0.0) * h)
    if dx or dy:
        moved = Image.new("RGBA", (canvas, canvas), (0, 0, 0, 0))
        moved.paste(layer, (dx, -dy))
        layer = moved
    sp = round(p.get("split", 0.0) * w / 2)          # 1.5.0：一分為二（史萊姆分裂）：兩份中心相距 split×身寬；要分得開需 split ＞ sx
    if sp:
        twin = Image.new("RGBA", (canvas, canvas), (0, 0, 0, 0))
        twin.paste(layer, (-sp, 0))
        right = Image.new("RGBA", (canvas, canvas), (0, 0, 0, 0))
        right.paste(layer, (sp, 0))
        twin.alpha_composite(right)
        layer = twin
    box = layer.getchannel("A").getbbox() or (0, 0, 1, 1)
    arr = np.array(layer.crop(box), dtype=np.float32)
    rgb, a = arr[..., :3], arr[..., 3:4]
    ds = p.get("desat", 0.0)
    if ds:
        lum = (rgb * np.array([0.299, 0.587, 0.114], dtype=np.float32)).sum(axis=2, keepdims=True)
        rgb = rgb * (1 - ds) + lum * ds
    tint = p.get("tint")
    if tint:
        rgb = rgb * (1 - tint[3]) + np.array(tint[:3], dtype=np.float32) * tint[3]
    fl = p.get("flash", 0.0)
    if fl:
        rgb = rgb * (1 - fl) + 255.0 * fl
    a = a * p.get("alpha", 1.0)
    if pixel:
        a = np.where(a >= 128, 255.0, 0.0) if p.get("alpha", 1.0) >= 1.0 else a
    return np.dstack([np.clip(rgb, 0, 255), np.clip(a, 0, 255)]).round().astype(np.uint8), box[:2]


def _place(fr: np.ndarray, x: int, y: int, w: int, h: int) -> np.ndarray:
    """把 fr 放進 w×h 透明格子的 (x, y)；超出格子的部分裁掉。"""
    cell = np.zeros((h, w, 4), dtype=np.uint8)
    xa, ya, xb, yb = max(0, x), max(0, y), min(w, x + fr.shape[1]), min(h, y + fr.shape[0])
    if xb > xa and yb > ya:
        cell[ya:yb, xa:xb] = fr[ya - y:yb - y, xa - x:xb - x]
    return cell


def render_frame(base: Image.Image, p: dict, facing: int, pixel: bool, canvas: int, pivot: tuple[int, int]) -> np.ndarray:
    """同 render_crop，但回傳整張畫布。"""
    fr, (x, y) = render_crop(base, p, facing, pixel, canvas, pivot)
    return _place(fr, x, y, canvas, canvas)


def run(src, out_dir, name, states=("idle", "hurt", "attack", "jump", "death"), facing="right", pixel=False, recipes_path=None, pad=2, size=None) -> dict:
    recipes = dict(RECIPES)
    if recipes_path:
        recipes.update(_art.read_json(recipes_path, {}))
    unknown = [s for s in states if s not in recipes]
    if unknown:
        raise ValueError(f"未知狀態 {unknown}；可用：{sorted(recipes)}（或用 --recipes 自訂）")
    arr = _art.load_rgba(src)
    bb = _art.alpha_bbox(arr)
    if bb is None:
        raise ValueError("輸入沒有不透明像素（先跑 art_cutout.py）")
    base = Image.fromarray(arr[bb[1]:bb[3], bb[0]:bb[2]], "RGBA")
    if size and max(base.size) != size:
        k = size / max(base.size)
        base = base.resize((max(1, round(base.width * k)), max(1, round(base.height * k))), Image.NEAREST if pixel else Image.LANCZOS)
    w, h = base.size
    canvas = int(max(w, h) * 3.2) + 8
    pivot = (canvas // 2, int(canvas * 0.72))
    f = 1 if facing == "right" else -1

    todo = [(st, p) for st in states for p in recipes[st]["frames"]]
    rendered = {st: [] for st in states}
    for (st, _), fr in zip(todo, _art.pmap(lambda t: render_crop(base, t[1], f, pixel, canvas, pivot), todo)):
        rendered[st].append(fr)
    # 所有狀態共用一個格子：左右取對稱最大外擴、上取最高、下固定為地面線
    px, py = pivot
    half, top = 1, 1
    for frs in rendered.values():
        for fr, (ox, oy) in frs:
            b = _art.alpha_bbox(fr)
            if b:
                half = max(half, px - ox - b[0], ox + b[2] - px)
                top = max(top, py - oy - b[1])
    cw, ch = half * 2 + pad * 2, top + pad * 2
    x0, y0 = px - half - pad, py - top - pad

    out_dir = Path(out_dir)
    states_meta, jobs = {}, []
    for st, frs in rendered.items():
        d = out_dir / st
        d.mkdir(parents=True, exist_ok=True)
        for old in d.glob("*.png"):
            old.unlink()
        files = [f"{name}_{st}_{j:02d}.png" for j in range(len(frs))]
        jobs += [(fr, at, d / fn) for (fr, at), fn in zip(frs, files)]
        states_meta[st] = {"frames": len(frs), "files": files, "fps": recipes[st].get("fps", 12), "loop": bool(recipes[st].get("loop", False)), "derived": True}
    _art.pmap(lambda t: _art.save_rgba(_place(t[0], t[1][0] - x0, t[1][1] - y0, cw, ch), t[2], fast=True), jobs)
    meta = {"name": name, "cell": [cw, ch], "anchor": {"x": 0.5, "y": round((ch - pad) / ch, 4)}, "align": "bottom", "pad": pad,
            "states": states_meta, "source": str(src), "facing": facing, "pixel": pixel}
    _art.write_json(out_dir / "frames.json", meta)
    return meta


def main() -> int:
    a = sys.argv[1:]
    if "--list" in a:
        for k, v in RECIPES.items():
            print(f"{k:7} {len(v['frames'])} 格 {v['fps']}fps {'循環' if v['loop'] else '單次'}")
        return 0
    opt = lambda n, d=None: a[a.index(n) + 1] if n in a else d
    src = Path(a[0])
    try:
        meta = run(src, opt("--out", "frames"), opt("--name", src.stem.replace("-cut", "")),
                   tuple(opt("--states", "idle,hurt,attack,jump,death").split(",")), opt("--facing", "right"),
                   "--pixel" in a, opt("--recipes"), int(opt("--pad", 2)), int(opt("--size")) if "--size" in a else None)
    except (ValueError, FileNotFoundError) as e:
        print(f"❌ {e}")
        return 2
    print("✅ 衍生 " + "、".join(f"{k}×{v['frames']}" for k, v in meta["states"].items()) + f"，格子 {meta['cell'][0]}×{meta['cell'][1]} → {opt('--out', 'frames')}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
