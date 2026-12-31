#!/usr/bin/env python3
"""art_qa.py — 圖集驗收：機器檢查 ＋ 給人看的動態 GIF 與接觸表（交付前必過）

Usage:
    python art_qa.py <atlas_dir> [--out <qa_dir>] [--key #RRGGBB] [--strict]

檢查（P0 擋、P1 擋、P2 提醒）：
    QA-01 P0  json↔png 一致：每格矩形在圖內、animations 指到的格都存在、manifest sha256 相符
    QA-02 P0  空格：某格不透明像素 < 0.2%
    QA-03 P0  圖集單邊 > 4096（多數手機 GPU 上限）；P2 > 2048（低階機）
    QA-04 P1  key 殘留：不透明像素貼近 key 色 > 0.3%（去背沒清乾淨，會看到綠／洋紅邊）
    QA-05 P1  切到邊：可見像素碰到格子上／左／右邊框（主體被裁掉）
    QA-06 P1  地面漂移：循環狀態（idle/walk/run）各格腳底高度差 > max(2px, 3% 格高)（會看到角色上下跳）
    QA-07 P2  體積抖動：同狀態各格不透明面積相對中位數差 > 35%（AI 產圖常見：每格大小不一、臉變了）
    QA-08 P2  alpha=0 像素帶殘色（線性取樣會滲邊；save 時應已清零）
產出：<qa_dir>/<state>.gif（棋盤底）、contact.png（全部格子：棋盤底＋key 色底並排）、qa-report.json

exit：0 無 P0/P1；1 有 P1；2 有 P0。--strict 時 P2 也算 1
"""
import sys

if __name__ == "__main__" and ({"-h", "--help"} & set(sys.argv[1:]) or len(sys.argv) < 2):
    print(__doc__ or "")
    raise SystemExit(0)

from pathlib import Path

import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
import _art  # noqa: E402

GROUNDED = {"idle", "walk", "run"}


def run(atlas_dir, out_dir=None, key=None, strict=False) -> dict:
    atlas_dir = Path(atlas_dir)
    out_dir = Path(out_dir) if out_dir else atlas_dir / "qa"
    man = _art.read_json(atlas_dir / "manifest.json")
    F: list[dict] = []
    add = lambda code, sev, msg: F.append({"code": code, "severity": sev, "msg": msg})
    if not man:
        add("QA-01", "P0", "找不到 manifest.json（先 art_pack.py）")
        return {"findings": F, "exit": 2}
    name = man["name"]
    sheet = _art.read_json(atlas_dir / man["atlas"]["data"])
    png = atlas_dir / man["atlas"]["image"]
    if not sheet or not png.exists():
        add("QA-01", "P0", "圖集 png 或 json 不存在")
        return {"findings": F, "exit": 2}
    atlas = _art.load_rgba(png)
    ah, aw = atlas.shape[:2]
    if _art.sha256_file(png) != man["atlas"].get("sha256"):
        add("QA-01", "P0", "圖集 png 與 manifest 的 sha256 不符（打包後被改過；重跑 art_pack.py）")
    if max(aw, ah) > 4096:
        add("QA-03", "P0", f"圖集 {aw}×{ah} 超過 4096")
    elif max(aw, ah) > 2048:
        add("QA-03", "P2", f"圖集 {aw}×{ah} 超過 2048，低階手機可能載不了")
    key_rgb = _art.parse_hex(key or man.get("key") or "") if (key or man.get("key")) else None

    cells: dict[str, list[np.ndarray]] = {}
    for st, keys in sheet.get("animations", {}).items():
        for k in keys:
            fr = sheet["frames"].get(k)
            if not fr:
                add("QA-01", "P0", f"animations.{st} 指到不存在的格 {k}"); continue
            r = fr["frame"]
            if r["x"] < 0 or r["y"] < 0 or r["x"] + r["w"] > aw or r["y"] + r["h"] > ah:
                add("QA-01", "P0", f"{k} 矩形超出圖集"); continue
            ss, so = fr.get("spriteSourceSize", {"x": 0, "y": 0}), fr.get("sourceSize", {"w": r["w"], "h": r["h"]})
            cell = np.zeros((so["h"], so["w"], 4), dtype=np.uint8)
            cell[ss["y"]:ss["y"] + r["h"], ss["x"]:ss["x"] + r["w"]] = atlas[r["y"]:r["y"] + r["h"], r["x"]:r["x"] + r["w"]]
            cells.setdefault(st, []).append(cell)
    for st in man["states"]:
        if len(cells.get(st, [])) != man["states"][st]["frames"]:
            add("QA-01", "P0", f"狀態 {st}：manifest 說 {man['states'][st]['frames']} 格，圖集有 {len(cells.get(st, []))} 格")

    for st, frs in cells.items():
        areas, bottoms = [], []
        derived_fade = st in ("death",)
        for i, c in enumerate(frs):
            op = c[..., 3] >= 128
            vis = c[..., 3] > 8
            cov = float(vis.mean())
            if cov < 0.002 and not (derived_fade and i >= len(frs) // 2):
                add("QA-02", "P0", f"{st}[{i}] 幾乎是空的（{cov:.2%}）")
            areas.append(float(op.sum()))
            ys = np.where(vis.any(axis=1))[0]
            bottoms.append(int(ys.max()) if len(ys) else -1)
            edge = vis[0, :].any() or vis[:, 0].any() or vis[:, -1].any()
            if edge:
                add("QA-05", "P1", f"{st}[{i}] 主體碰到格子上／左／右邊（被裁切；加大 --pad 或重切）")
            if key_rgb is not None:
                leak = _art.key_leak_share(c, key_rgb)
                if leak > 0.003:
                    add("QA-04", "P1", f"{st}[{i}] key 色殘留 {leak:.2%}（調 art_cutout --t-hard／--reach，或換離主體更遠的 key）")
            if (c[..., :3][c[..., 3] == 0] != 0).any():
                add("QA-08", "P2", f"{st}[{i}] alpha=0 的像素帶殘色")
        if st in GROUNDED and len(frs) > 1:
            b = [x for x in bottoms if x >= 0]
            lim = max(2, round(frs[0].shape[0] * 0.03))
            if b and (max(b) - min(b)) > lim:
                add("QA-06", "P1", f"{st} 腳底高度差 {max(b) - min(b)}px > {lim}px（用 art_slice --align bottom 重排）")
        if not man["states"].get(st, {}).get("derived") and len(areas) > 2:
            med = float(np.median(areas))
            worst = max(abs(a - med) / med for a in areas) if med > 0 else 0
            if worst > 0.35:
                add("QA-07", "P2", f"{st} 各格面積差最大 {worst:.0%}（每格大小不一；AI 產圖請重產該列或挑格）")

    # 給人看的產物
    out_dir.mkdir(parents=True, exist_ok=True)
    cw, ch = man["cell"]

    def gif(item):
        st, frs = item
        z = max(1, min(4, 256 // max(cw, ch)))
        ims = []
        for c in frs:
            bg = _art.checker(cw * z, ch * z, 8).convert("RGBA")
            fg = Image.fromarray(c, "RGBA").resize((cw * z, ch * z), Image.NEAREST)
            ims.append(Image.alpha_composite(bg, fg).convert("P", palette=Image.ADAPTIVE, colors=128))
        if ims:
            ims[0].save(out_dir / f"{st}.gif", save_all=True, append_images=ims[1:], duration=int(1000 / man["states"][st]["fps"]),
                        loop=0 if man["states"][st]["loop"] else 1, disposal=2)
    _art.pmap(gif, cells.items())
    order = [(st, c) for st, frs in cells.items() for c in frs]
    if order:
        cols = max(len(v) for v in cells.values())
        rows = len(cells)
        sheet_img = Image.new("RGB", (cols * cw * 2 + 6, rows * ch), (40, 40, 44))
        kc = key_rgb or (0, 255, 0)
        for r, (st, frs) in enumerate(cells.items()):
            for i, c in enumerate(frs):
                fg = Image.fromarray(c, "RGBA")
                a = _art.checker(cw, ch, 6).convert("RGBA"); a.alpha_composite(fg)
                b = Image.new("RGBA", (cw, ch), (*kc, 255)); b.alpha_composite(fg)
                sheet_img.paste(a.convert("RGB"), (i * cw, r * ch))
                sheet_img.paste(b.convert("RGB"), (cols * cw + 6 + i * cw, r * ch))
        sheet_img.save(out_dir / "contact.png")

    sev = {s: sum(f["severity"] == s for f in F) for s in ("P0", "P1", "P2")}
    code = 2 if sev["P0"] else 1 if sev["P1"] or (strict and sev["P2"]) else 0
    rep = {"name": name, "atlas": [aw, ah], "states": {st: len(v) for st, v in cells.items()}, "summary": sev,
           "verdict": "fail" if code == 2 else "needs-fix" if code == 1 else "pass", "findings": F, "exit": code}
    _art.write_json(out_dir / "qa-report.json", rep)
    return rep


def main() -> int:
    a = sys.argv[1:]
    opt = lambda n, d=None: a[a.index(n) + 1] if n in a else d
    rep = run(a[0], opt("--out"), opt("--key"), "--strict" in a)
    for f in rep["findings"]:
        print(f"[{f['severity']}] {f['code']} {f['msg']}")
    s = rep.get("summary", {"P0": 1, "P1": 0, "P2": 0})
    mark = "❌" if rep["exit"] == 2 else "⚠️" if rep["exit"] == 1 else "✅"
    print(f"{mark} QA {rep.get('verdict', 'fail')} · P0:{s['P0']} P1:{s['P1']} P2:{s['P2']}")
    return rep["exit"]


if __name__ == "__main__":
    raise SystemExit(main())
