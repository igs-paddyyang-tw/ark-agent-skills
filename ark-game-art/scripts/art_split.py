#!/usr/bin/env python3
"""art_split.py — 一張「很多角色排在一起」的素材表 → 每個角色一張透明 PNG（依輪廓切，1.3.0）

Usage:
    python art_split.py <素材表.png> --out <dir> [--key auto|#RRGGBB] [--min-px 400] [--join 0] [--pad 6]
                        [--split-x 660,1200] [--prefix q]

什麼時候用：AI 產的「圖鑑表／素材表」（例：112 隻 Q 版魚排成格子），格線不整齊、同一列的角色靠得很近。
    art_slice 用「整條空白」切格，這種表常常整列黏成一格（12-16 實測只切出 24 格）；本工具改用**每個角色自己的輪廓**。
做法：
    1. 去背（同 art_cutout；素材已透明就原樣用）
    2. alpha > 40 的像素做 8 連通，小於 --min-px 的碎片丟掉；--join N 先擴張 N px 再連通（觸鬚、氣泡等斷開的部件併回本體）
    3. 每個輪廓裁成一張（四邊留 --pad），只保留本輪廓的像素（相鄰角色伸進框裡的部分清掉）
    4. 命名＝面板＋列＋欄：--split-x 給面板分界 x（左右兩大塊的表要給），列依 y 中心分群（容許＝中位高度 × 0.45）
輸出：<dir>/<prefix>_p<面板>r<列>c<欄>.png、<dir>/split.json（每張的 bbox、面積、列欄）
    之後每張用 art_run.py 做狀態：python art_run.py <dir>/q_p1r01c1.png --run runs/x --states swim,hit,death --recipes recipes/fish.json

exit：0 成功；2 輸入不可用（切不出任何角色）
"""
import sys

if __name__ == "__main__" and ({"-h", "--help"} & set(sys.argv[1:]) or len(sys.argv) < 2):
    print(__doc__ or "")
    raise SystemExit(0)

from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import _art  # noqa: E402
import art_cutout  # noqa: E402


def run(src, out_dir, key="auto", min_px=400, join=0, pad=6, split_x=(), prefix="q") -> dict:
    out_dir = Path(out_dir); out_dir.mkdir(parents=True, exist_ok=True)
    cut = out_dir / "_cut.png"
    rep = art_cutout.run(src, cut, key=key)
    a = _art.load_rgba(cut); cut.unlink()
    mask = a[..., 3] > 40
    lab, _ = _art.label_regions(_art.dilate(mask, join) if join else mask)
    ids, counts = np.unique(lab[(lab > 0) & mask], return_counts=True)
    blobs = []
    for i, c in zip(ids, counts):
        if c < min_px:
            continue
        ys, xs = np.where((lab == i) & mask)
        blobs.append({"id": int(i), "y0": int(ys.min()), "y1": int(ys.max()), "x0": int(xs.min()), "x1": int(xs.max()), "px": int(c)})
    if not blobs:
        raise ValueError(f"切不出任何角色（alpha>40 且 ≥ {min_px} px 的輪廓為 0）→ 檢查去背或降 --min-px")
    edges = sorted(split_x)
    for b in blobs:
        cx = (b["x0"] + b["x1"]) / 2
        b["panel"] = 1 + sum(cx >= e for e in edges)
    tol = float(np.median([b["y1"] - b["y0"] for b in blobs])) * 0.45
    items = []
    for p in sorted({b["panel"] for b in blobs}):
        rows = []
        for b in sorted((b for b in blobs if b["panel"] == p), key=lambda b: (b["y0"] + b["y1"]) / 2):
            cy = (b["y0"] + b["y1"]) / 2
            if rows and abs(cy - rows[-1]["cy"]) <= tol:
                rows[-1]["items"].append(b); rows[-1]["cy"] = np.mean([(x["y0"] + x["y1"]) / 2 for x in rows[-1]["items"]])
            else:
                rows.append({"cy": cy, "items": [b]})
        for r, row in enumerate(rows, 1):
            for c, b in enumerate(sorted(row["items"], key=lambda b: b["x0"]), 1):
                name = f"{prefix}_p{p}r{r:02d}c{c}"
                Y0, X0 = max(0, b["y0"] - pad), max(0, b["x0"] - pad)
                Y1, X1 = min(a.shape[0], b["y1"] + pad + 1), min(a.shape[1], b["x1"] + pad + 1)
                crop = a[Y0:Y1, X0:X1].copy()
                crop[lab[Y0:Y1, X0:X1] != b["id"]] = 0
                _art.save_rgba(crop, out_dir / f"{name}.png")
                items.append({"name": name, "panel": p, "row": r, "col": c, "bbox": [b["x0"], b["y0"], b["x1"], b["y1"]], "px": b["px"]})
    meta = {"source": str(src), "key": rep.get("key"), "count": len(items), "min_px": min_px, "join": join, "split_x": list(edges), "items": items}
    _art.write_json(out_dir / "split.json", meta)
    return meta


def main() -> int:
    a = sys.argv[1:]
    opt = lambda n, d=None: a[a.index(n) + 1] if n in a else d
    if not opt("--out"):
        print("用法：art_split.py <素材表.png> --out <dir> [--key auto] [--min-px 400] [--join 0] [--pad 6] [--split-x x1,x2] [--prefix q]"); return 2
    sx = tuple(int(v) for v in opt("--split-x").split(",")) if opt("--split-x") else ()
    try:
        m = run(a[0], opt("--out"), key=opt("--key", "auto"), min_px=int(opt("--min-px", 400)), join=int(opt("--join", 0)),
                pad=int(opt("--pad", 6)), split_x=sx, prefix=opt("--prefix", "q"))
    except (ValueError, FileNotFoundError) as e:
        print(f"❌ {e}"); return 2
    per = {}
    for it in m["items"]:
        per.setdefault(it["panel"], {}).setdefault(it["row"], 0); per[it["panel"]][it["row"]] += 1
    print(f"✅ 切出 {m['count']} 個角色 → {opt('--out')}（" + "；".join(f"面板{p}：" + "/".join(str(v) for v in rows.values()) for p, rows in per.items()) + "）")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
