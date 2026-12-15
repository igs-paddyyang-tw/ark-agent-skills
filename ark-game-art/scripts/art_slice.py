#!/usr/bin/env python3
"""art_slice.py — 連續圖（已去背）→ 逐格 PNG，統一格子尺寸、腳底對齊

Usage:
    python art_slice.py <cut.png> --out <frames_dir> --name <id>
                        [--states idle:4,walk:6 | --state walk] [--grid CxR] [--gap 3] [--min-size 6]
                        [--align bottom|center] [--pad 2] [--append]

切法：
    預設（自動）  依 alpha 投影找空白：先切橫列，再切每列的格；小於 --min-size 的碎片併入鄰格
    --grid CxR    等分切（格線整齊的 sheet 用這個最穩）
狀態對應：
    --states idle:4,walk:6  依列順序（row-major）分配；**格數對不上就 exit 2 並印實際找到的格數**，不硬湊
    --state walk            整張當一個狀態
    都不給                  每列一個狀態 row1,row2…
輸出：
    <frames_dir>/<state>/<id>_<state>_NN.png、<frames_dir>/frames.json（cell、anchor、各狀態格數）
    --append：併入既有 frames.json（AI 產圖路徑一列一列加；格子尺寸取聯集並重排）

exit：0 成功；2 格數不符或切不出格
"""
import sys

if __name__ == "__main__" and ({"-h", "--help"} & set(sys.argv[1:]) or len(sys.argv) < 2):
    print(__doc__ or "")
    raise SystemExit(0)

from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import _art  # noqa: E402


def _runs(occupied: np.ndarray, gap: int, min_size: int) -> list[tuple[int, int]]:
    """把一維 occupancy 切成區段：空白連續 ≥ gap 才算分隔；太小的區段併入較近的鄰段。"""
    segs, start, blank = [], None, 0
    for i, v in enumerate(occupied):
        if v:
            if start is None:
                start = i
            blank = 0
        elif start is not None:
            blank += 1
            if blank >= gap:
                segs.append((start, i - blank + 1)); start = None; blank = 0
    if start is not None:
        segs.append((start, len(occupied) - blank))
    merged: list[tuple[int, int]] = []
    for s in segs:
        if merged and (s[1] - s[0]) < min_size:
            merged[-1] = (merged[-1][0], s[1])
        elif merged and (merged[-1][1] - merged[-1][0]) < min_size:
            merged[-1] = (merged[-1][0], s[1])
        else:
            merged.append(s)
    return merged


def find_rows(arr: np.ndarray, gap=3, min_size=6, grid=None) -> list[list[np.ndarray]]:
    h, w = arr.shape[:2]
    if grid:
        c, r = grid
        return [[arr[y * h // r:(y + 1) * h // r, x * w // c:(x + 1) * w // c] for x in range(c)] for y in range(r)]
    op = arr[..., 3] > 8
    rows = []
    for y0, y1 in _runs(op.any(axis=1), gap, min_size):
        band = arr[y0:y1]
        rows.append([band[:, x0:x1] for x0, x1 in _runs(op[y0:y1].any(axis=0), gap, min_size)])
    return rows


def parse_states(s: str) -> list[tuple[str, int]]:
    out = []
    for part in s.split(","):
        n, c = part.split(":")
        out.append((n.strip(), int(c)))
    return out


def run(src, out_dir, name, states=None, state=None, grid=None, gap=3, min_size=6, align="bottom", pad=2, append=False) -> dict:
    arr = _art.load_rgba(src)
    rows = find_rows(arr, gap, min_size, grid)
    flat = [f for r in rows for f in r if _art.alpha_bbox(f) is not None]
    if not flat:
        raise ValueError("切不出任何格（圖是空的或還沒去背？先跑 art_cutout.py）")
    if states:
        want = sum(c for _, c in states)
        if want != len(flat):
            raise ValueError(f"格數不符：--states 共 {want} 格，實際切出 {len(flat)} 格（各列 {[len(r) for r in rows]}）；調 --gap／--grid 或修正 --states")
        groups, i = [], 0
        for n, c in states:
            groups.append((n, flat[i:i + c])); i += c
    elif state:
        groups = [(state, flat)]
    else:
        groups = [(f"row{i + 1}", [f for f in r if _art.alpha_bbox(f) is not None]) for i, r in enumerate(rows)]

    out_dir = Path(out_dir)
    meta = _art.read_json(out_dir / "frames.json", {}) if append else {}
    existing: list[tuple[str, list[np.ndarray]]] = []
    for st, info in (meta.get("states") or {}).items():
        if st in dict(groups):
            continue
        existing.append((st, [_art.load_rgba(out_dir / st / f) for f in info["files"]]))
    allg = existing + groups
    cells, (cw, ch) = _art.to_uniform_cells([f for _, fs in allg for f in fs], pad, align)
    states_meta, i = {}, 0
    for st, fs in allg:
        d = out_dir / st
        d.mkdir(parents=True, exist_ok=True)
        for old in d.glob("*.png"):
            old.unlink()
        files = []
        for j in range(len(fs)):
            fn = f"{name}_{st}_{j:02d}.png"
            _art.save_rgba(cells[i], d / fn); files.append(fn); i += 1
        prev = (meta.get("states") or {}).get(st, {})
        states_meta[st] = {"frames": len(fs), "files": files, **{k: prev[k] for k in ("fps", "loop") if k in prev}}
    meta = {"name": name, "cell": [cw, ch], "anchor": {"x": 0.5, "y": 1.0} if align == "bottom" else {"x": 0.5, "y": 0.5},
            "align": align, "pad": pad, "states": states_meta, "source": meta.get("source", str(src))}
    _art.write_json(out_dir / "frames.json", meta)
    return meta


def main() -> int:
    a = sys.argv[1:]
    opt = lambda n, d=None: a[a.index(n) + 1] if n in a else d
    src = Path(a[0])
    grid = tuple(int(v) for v in opt("--grid").lower().split("x")) if "--grid" in a else None
    try:
        meta = run(src, opt("--out", "frames"), opt("--name", src.stem.replace("-cut", "")),
                   parse_states(opt("--states")) if "--states" in a else None, opt("--state"), grid,
                   int(opt("--gap", 3)), int(opt("--min-size", 6)), opt("--align", "bottom"), int(opt("--pad", 2)), "--append" in a)
    except (ValueError, FileNotFoundError) as e:
        print(f"❌ {e}")
        return 2
    summary = "、".join(f"{k}×{v['frames']}" for k, v in meta["states"].items())
    print(f"✅ 切格 {summary}，格子 {meta['cell'][0]}×{meta['cell'][1]}（{meta['align']} 對齊）→ {opt('--out', 'frames')}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
