#!/usr/bin/env python3
"""art_merge.py — 多個 frames 目錄（切格＋衍生）→ 一個 frames 目錄，之後一份圖集（1.2.0）

Usage:
    python art_merge.py <frames_a> <frames_b> [...] --out <frames_dir> [--name <id>]

為什麼要合：切格（連續圖，例：魚游動）與衍生（立繪，例：受擊、死亡）的格子尺寸不同，
    規定不能寫進同一個 frames 目錄；分兩份圖集，client 就要載兩份、切狀態時換貼圖。
做法：以各來源的 anchor（腳底點）對齊，格子取「anchor 上下左右各自的最大值」的聯集，
    每格原樣貼到新格子（不縮放、不重畫），anchor 換算成新格子的比例。狀態名重複 → exit 2。
輸出：<frames_dir>/<state>/<id>_<state>_NN.png、frames.json（cell、anchor、states 含 fps／loop／derived／from）

exit：0 成功；2 輸入不可用（缺 frames.json、狀態名衝突、名稱不一致）
"""
import sys

if __name__ == "__main__" and ({"-h", "--help"} & set(sys.argv[1:]) or len(sys.argv) < 2):
    print(__doc__ or "")
    raise SystemExit(0)

import math
import shutil
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import _art  # noqa: E402


def run(sources, out_dir, name=None) -> dict:
    metas = []
    for s in sources:
        m = _art.read_json(Path(s) / "frames.json")
        if not m:
            raise ValueError(f"{s} 沒有 frames.json（先跑 art_slice／art_derive）")
        metas.append((Path(s), m))
    name = name or metas[0][1]["name"]
    seen = {}
    for src, m in metas:
        for st in m["states"]:
            if st in seen:
                raise ValueError(f"狀態「{st}」同時出現在 {seen[st]} 與 {src} → 改名後再合（例：--states swim2:4）")
            seen[st] = src
    # 以 anchor 為原點：左、右、上、下各取最大
    L = R = U = D = 0
    for _, m in metas:
        cw, ch = m["cell"]; ax, ay = m["anchor"]["x"] * cw, m["anchor"]["y"] * ch
        L, R, U, D = max(L, ax), max(R, cw - ax), max(U, ay), max(D, ch - ay)
    W, H = int(math.ceil(L + R)), int(math.ceil(U + D))
    nax, nay = L / W, U / H
    out_dir = Path(out_dir)
    if out_dir.exists():
        shutil.rmtree(out_dir)
    out_dir.mkdir(parents=True)
    states = {}
    for src, m in metas:
        cw, ch = m["cell"]; ox, oy = int(round(L - m["anchor"]["x"] * cw)), int(round(U - m["anchor"]["y"] * ch))
        for st, info in m["states"].items():
            (out_dir / st).mkdir()
            files = info.get("files") or sorted(p.name for p in (src / st).glob("*.png"))
            out_files = []
            for i, f in enumerate(files):
                a = _art.load_rgba(src / st / f)
                canvas = np.zeros((H, W, 4), dtype=np.uint8)
                h, w = a.shape[:2]
                canvas[oy:oy + h, ox:ox + w] = a
                fn = f"{name}_{st}_{i:02d}.png"
                _art.save_rgba(canvas, out_dir / st / fn)
                out_files.append(fn)
            states[st] = {**{k: v for k, v in info.items() if k != "files"}, "frames": len(out_files), "files": out_files, "from": str(src)}
    meta = {"name": name, "cell": [W, H], "anchor": {"x": round(nax, 4), "y": round(nay, 4)}, "align": "anchor", "pad": metas[0][1].get("pad", 2),
            "states": states, "merged_from": [str(s) for s, _ in metas], "key": metas[0][1].get("key"),
            "pixel": any(m.get("pixel") for _, m in metas)}
    _art.write_json(out_dir / "frames.json", meta)
    return meta


def main() -> int:
    a = sys.argv[1:]
    opt = lambda n, d=None: a[a.index(n) + 1] if n in a else d
    srcs = [x for i, x in enumerate(a) if not x.startswith("--") and (i == 0 or a[i - 1] not in ("--out", "--name"))]
    if not opt("--out") or len(srcs) < 2:
        print("用法：art_merge.py <frames_a> <frames_b> [...] --out <frames_dir> [--name id]"); return 2
    try:
        m = run(srcs, opt("--out"), opt("--name"))
    except ValueError as e:
        print(f"❌ {e}"); return 2
    print(f"✅ 合併 {len(srcs)} 份 → {m['cell'][0]}×{m['cell'][1]}，" + "、".join(f"{k}×{v['frames']}" for k, v in m["states"].items()))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
