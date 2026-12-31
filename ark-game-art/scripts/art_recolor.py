#!/usr/bin/env python3
"""art_recolor.py — 換色變體：同一套逐格圖 → N 套配色（決定性；小怪換色、稀有度、陣營色）

Usage:
    python art_recolor.py <frames_dir> --name <變體名> --out <新 frames_dir>
                          ( --hue <度> [--only-hue 起-迄] [--sat 1.0] [--val 1.0] | --map map.json [--tol 40] )
                          [--protect "#RRGGBB,#RRGGBB"] [--protect-tol 36]

兩種換法：
    --hue 160            整體色相旋轉 160°；--only-hue 10-50 只轉落在該色相範圍的像素（例：只換橘色身體，藍圍巾不動）
                         低彩度像素（灰、黑線、白）自動不動；--sat/--val 乘上彩度／明度
    --map map.json       {"#FF8A3C": "#4CC3FF", ...} 指定色 → 指定色；--tol 內線性過渡，保留原本明暗差
    --protect            指定不能動的顏色（眼睛、膚色），距離 ≤ --protect-tol 的像素原樣保留
規則：alpha 不動、格子尺寸不動、檔名把 <原名> 換成 <變體名>；frames.json 一併複製（name 改掉）

exit：0 成功；2 參數或輸入錯
"""
import sys

if __name__ == "__main__" and ({"-h", "--help"} & set(sys.argv[1:]) or len(sys.argv) < 2):
    print(__doc__ or "")
    raise SystemExit(0)

from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import _art  # noqa: E402


def rgb_to_hsv(rgb: np.ndarray) -> np.ndarray:
    r, g, b = rgb[..., 0], rgb[..., 1], rgb[..., 2]
    mx, mn = rgb.max(-1), rgb.min(-1)
    df = mx - mn
    h = np.zeros_like(mx)
    m = df > 1e-6
    rm, gm, bm = m & (mx == r), m & (mx == g) & (mx != r), m & (mx == b) & (mx != r) & (mx != g)
    h[rm] = ((g - b)[rm] / df[rm]) % 6
    h[gm] = (b - r)[gm] / df[gm] + 2
    h[bm] = (r - g)[bm] / df[bm] + 4
    s = np.where(mx > 1e-6, df / np.maximum(mx, 1e-6), 0)
    return np.stack([h * 60.0, s, mx], -1)


def hsv_to_rgb(hsv: np.ndarray) -> np.ndarray:
    h, s, v = hsv[..., 0] / 60.0, hsv[..., 1], hsv[..., 2]
    i = np.floor(h).astype(int) % 6
    f = h - np.floor(h)
    p, q, t = v * (1 - s), v * (1 - s * f), v * (1 - s * (1 - f))
    out = np.zeros(hsv.shape, dtype=np.float32)
    for k, (a, b, c) in enumerate([(v, t, p), (q, v, p), (p, v, t), (p, q, v), (t, p, v), (v, p, q)]):
        m = i == k
        out[m] = np.stack([a[m], b[m], c[m]], -1)
    return out


def recolor(arr: np.ndarray, hue=None, only_hue=None, sat=1.0, val=1.0, cmap=None, tol=40.0, protect=(), protect_tol=36.0) -> np.ndarray:
    """只算看得到的像素（alpha>0）；全透明像素原樣帶過（save_rgba 會把它們的 RGB 清 0）。"""
    vis = arr[..., 3] > 0
    if not vis.all():
        res = arr.copy()
        if vis.any():
            res[vis] = recolor(arr[vis][None], hue, only_hue, sat, val, cmap, tol, protect, protect_tol)[0]
        return res
    rgb = arr[..., :3].astype(np.float32)
    out = rgb.copy()
    if cmap:
        for src, dst in cmap.items():
            s, d = np.array(_art.parse_hex(src), np.float32), np.array(_art.parse_hex(dst), np.float32)
            dist = np.linalg.norm(rgb - s, axis=2)
            wgt = np.clip(1 - dist / tol, 0, 1)[..., None]
            out = out * (1 - wgt) + np.clip(rgb - s + d, 0, 255) * wgt   # 保留與來源色的明暗差
    else:
        hsv = rgb_to_hsv(rgb / 255.0)
        m = hsv[..., 1] > 0.18
        if only_hue:
            lo, hi = only_hue
            hh = hsv[..., 0]
            m &= ((hh >= lo) & (hh <= hi)) if lo <= hi else ((hh >= lo) | (hh <= hi))
        hsv2 = hsv[m]          # 只有真的要換色的像素才轉回 RGB
        hsv2[..., 0] = (hsv2[..., 0] + (hue or 0)) % 360
        hsv2[..., 1] = np.clip(hsv2[..., 1] * sat, 0, 1)
        hsv2[..., 2] = np.clip(hsv2[..., 2] * val, 0, 1)
        out[m] = hsv_to_rgb(hsv2) * 255.0
    for pc in protect:
        keep = np.linalg.norm(rgb - np.array(_art.parse_hex(pc), np.float32), axis=2) <= protect_tol
        out[keep] = rgb[keep]
    return np.dstack([np.clip(out, 0, 255).round().astype(np.uint8), arr[..., 3]])


def run(frames_dir, out_dir, variant, **kw) -> dict:
    frames_dir, out_dir = Path(frames_dir), Path(out_dir)
    meta = _art.read_json(frames_dir / "frames.json")
    if not meta:
        raise ValueError(f"{frames_dir} 沒有 frames.json（先 art_slice.py 或 art_derive.py）")
    base = meta["name"]
    new = {**meta, "name": variant, "variant_of": base, "states": {}}
    jobs = []
    for st, info in meta["states"].items():
        files = []
        for fn in info["files"]:
            nf = fn.replace(base, variant, 1)
            jobs.append((frames_dir / st / fn, out_dir / st / nf)); files.append(nf)
        new["states"][st] = {**info, "files": files}
    _art.pmap(lambda t: _art.save_rgba(recolor(_art.load_rgba(t[0]), **kw), t[1], fast=True), jobs)
    _art.write_json(out_dir / "frames.json", new)
    return {"frames": len(jobs), "variant": variant}


def main() -> int:
    a = sys.argv[1:]
    opt = lambda n, d=None: a[a.index(n) + 1] if n in a else d
    if "--name" not in a or "--out" not in a or ("--hue" not in a and "--map" not in a):
        print("❌ 需要 --name、--out，以及 --hue 或 --map 其一（--help 看用法）")
        return 2
    only = tuple(float(v) for v in opt("--only-hue").split("-")) if "--only-hue" in a else None
    try:
        r = run(a[0], opt("--out"), opt("--name"), hue=float(opt("--hue", 0)), only_hue=only, sat=float(opt("--sat", 1.0)), val=float(opt("--val", 1.0)),
                cmap=_art.read_json(opt("--map")) if "--map" in a else None, tol=float(opt("--tol", 40)),
                protect=tuple(p for p in opt("--protect", "").split(",") if p), protect_tol=float(opt("--protect-tol", 36)))
    except (ValueError, FileNotFoundError) as e:
        print(f"❌ {e}")
        return 2
    print(f"✅ 變體 {r['variant']}：{r['frames']} 格 → {opt('--out')}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
