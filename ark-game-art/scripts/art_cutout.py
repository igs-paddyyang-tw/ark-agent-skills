#!/usr/bin/env python3
"""art_cutout.py — 素材去背：純色背景 → 真 alpha（軟邊保留、去溢色）

Usage:
    python art_cutout.py <素材.png> --out <cut.png> [--key auto|#RRGGBB|green|magenta] [--t-hard N] [--t-soft N]
                         [--reach 3] [--keep-holes] [--report cut.json]

行為：
    --key auto（預設）  由邊框取背景色；邊框多數透明 → 視為已去背，原樣輸出
    綠／洋紅等 chroma 底  硬切 70／軟邊 150＋despill；白底、灰底等非 chroma  硬切 26／軟邊 64、不 despill
    邊緣抗鋸齒像素不是直接砍掉，而是解混色成「主體色＋部分 alpha」——髮絲、細線不會變鋸齒
    主體內部（離背景遠）的近 key 色不動；被主體包住的背景口袋預設清掉（--keep-holes 保留）

exit：0 成功；2 無法去背（邊框非單一色、去背後無主體）——失敗即擋，不輸出半成品
"""
import sys

if __name__ == "__main__" and ({"-h", "--help"} & set(sys.argv[1:]) or len(sys.argv) < 2):
    print(__doc__ or "")
    raise SystemExit(0)

from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import _art  # noqa: E402


def run(src, out, key="auto", t_hard=None, t_soft=None, reach=3, holes=True) -> dict:
    arr = _art.load_rgba(src)
    k = None if key in (None, "auto") else _art.parse_hex(key)
    res, stats = _art.cutout(arr, key=k, t_hard=t_hard, t_soft=t_soft, reach=reach, holes=holes)
    _art.save_rgba(res, out)
    stats.update(source=str(src), out=str(out), size=[int(arr.shape[1]), int(arr.shape[0])])
    return stats


def main() -> int:
    a = sys.argv[1:]
    opt = lambda n, d=None: a[a.index(n) + 1] if n in a else d
    src = Path(a[0])
    out = Path(opt("--out", src.with_name(src.stem + "-cut.png")))
    try:
        st = run(src, out, opt("--key", "auto"), int(opt("--t-hard")) if "--t-hard" in a else None,
                 int(opt("--t-soft")) if "--t-soft" in a else None, int(opt("--reach", 3)), "--keep-holes" not in a)
    except (ValueError, FileNotFoundError) as e:
        print(f"❌ {e}")
        return 2
    if "--report" in a:
        _art.write_json(opt("--report"), st)
    if st["mode"] == "already-transparent":
        print(f"✅ 已是透明底，原樣輸出 → {out}")
    else:
        print(f"✅ 去背 key={st['key']}（{'chroma' if st['chroma'] else '一般底色'}）移除 {st['removed_share']:.0%}、軟邊 {st['soft_px']} px、主體 {st['subject_share']:.0%} → {out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
