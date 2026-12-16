#!/usr/bin/env python3
"""art_run.py — 一鍵管線：素材 → 去背 → 切格或衍生 → （換色變體）→ 圖集 → 驗收

Usage:
    python art_run.py <素材.png> --run <run_dir> --name <id> [--mode auto|still|sheet]
                      [--states ...] [--grid CxR] [--pixel] [--size N] [--facing right|left] [--key auto|#RRGGBB]
                      [--variant 名稱:hue=160[:only=10-50] ...] [--align bottom|center] [--recipes my.json]
                      [--derive hit,death]   # sheet：切格後再從第 1 格衍生這些狀態，合成一份圖集（1.2.0）
    python art_run.py --from-raw <run_dir>        # AI 狀態列路徑：raw/<state>.png（art_prompt.py 準備的）→ 圖集

模式：
    auto（預設）  去背後自動切格；切出 1 格 → still（衍生動畫）、多格 → sheet（照素材的格）
    still         一張立繪 → art_derive 的狀態（--states idle,hurt,attack,jump,death）
    sheet         連續圖 → 逐格（--states idle:4,walk:6 指定各狀態格數；不給則每列一個狀態）
run 目錄（契約見 references/pipeline-contract.md）：
    input/ 原素材副本（永不改寫）｜cut/ 去背結果與報告｜frames/ 逐格｜variants/<名稱>/ 換色逐格
    atlas/ 與 atlas-<變體>/ 圖集＋manifest＋preview.html＋assetpack/｜qa/ 在各 atlas 目錄下

exit：0 全部通過；1 QA 有 P1；2 任一步失敗或 QA 有 P0（失敗即停，不產半套）
"""
import sys

if __name__ == "__main__" and ({"-h", "--help"} & set(sys.argv[1:]) or len(sys.argv) < 2):
    print(__doc__ or "")
    raise SystemExit(0)

import shutil
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import _art  # noqa: E402
import art_cutout, art_derive, art_merge, art_pack, art_qa, art_recolor, art_slice  # noqa: E402


def _variant_kw(v: str):
    parts = v.split(":")
    kw = {p.split("=")[0]: p.split("=")[1] for p in parts[1:]}
    return parts[0], dict(hue=float(kw.get("hue", 0)), sat=float(kw.get("sat", 1.0)), val=float(kw.get("val", 1.0)),
                          only_hue=tuple(float(x) for x in kw["only"].split("-")) if "only" in kw else None)


def _finish(run: Path, frames: Path, key, variants, label="atlas", rederive=None) -> int:
    meta = _art.read_json(frames / "frames.json")
    meta["key"] = key
    _art.write_json(frames / "frames.json", meta)
    worst = 0
    targets = [(frames, run / label)]
    for v in variants:
        vname, kw = _variant_kw(v)
        vd = run / "variants" / vname
        if rederive:      # still：換色立繪 → 重新衍生
            cut, dkw = rederive
            vcut = run / "cut" / f"{vname}.png"
            _art.save_rgba(art_recolor.recolor(_art.load_rgba(cut), **kw), vcut)
            vm = art_derive.run(vcut, vd, vname, **dkw)
            vm.update(key=key, variant_of=meta["name"]); _art.write_json(vd / "frames.json", vm)
        else:             # sheet：逐格換色
            art_recolor.run(frames, vd, vname, **kw)
        print(f"✅ 變體 {vname}")
        targets.append((vd, run / f"{label}-{vname}"))
    for fd, ad in targets:
        m = art_pack.run(fd, ad)
        rep = art_qa.run(ad)
        for f in rep["findings"]:
            print(f"   [{f['severity']}] {f['code']} {f['msg']}")
        s = rep["summary"]
        print(f"{'✅' if rep['exit'] == 0 else '⚠️' if rep['exit'] == 1 else '❌'} {m['name']}：圖集 {m['atlas']['size'][0]}×{m['atlas']['size'][1]} · QA {rep['verdict']}（P0:{s['P0']} P1:{s['P1']} P2:{s['P2']}）→ {ad}")
        worst = max(worst, rep["exit"])
    return worst


def from_raw(run: Path) -> int:
    req = _art.read_json(run / "art-request.json")
    if not req:
        print(f"❌ {run} 沒有 art-request.json（先 art_prompt.py）"); return 2
    frames = run / "frames"
    if frames.exists():
        shutil.rmtree(frames)
    missing = [s for s, i in req["states"].items() if not (run / i["raw"]).exists()]
    if missing:
        print(f"❌ 缺 raw 圖：{['raw/' + m + '.png' for m in missing]}（還沒產完，不打半套）"); return 2
    for st, info in req["states"].items():
        cut = run / "cut" / f"{st}.png"
        stt = art_cutout.run(run / info["raw"], cut, key=req["key"])
        _art.write_json(run / "cut" / f"{st}.json", stt)
        n = info["frames"]
        try:
            art_slice.run(cut, frames, req["name"], state=st, append=True, gap=max(3, req["cell"] // 40))
            got = _art.read_json(frames / "frames.json")["states"][st]["frames"]
            if got != n:
                art_slice.run(cut, frames, req["name"], state=st, append=True, grid=(n, 1))
                print(f"⚠️  {st}：自動切出 {got} 格 ≠ 要求 {n} 格，改用等分 {n}×1（請看 qa/contact.png 確認沒有切到相鄰姿勢）")
        except ValueError as e:
            print(f"❌ {st}：{e}"); return 2
        print(f"✅ {st}：去背＋切 {n} 格")
    return _finish(run, frames, req["key"], [])


def main() -> int:
    a = sys.argv[1:]
    opt = lambda n, d=None: a[a.index(n) + 1] if n in a else d
    if a[0] == "--from-raw":
        return from_raw(Path(a[1]))
    src, run = Path(a[0]), Path(opt("--run", "art-run"))
    name = opt("--name", src.stem)
    mode = opt("--mode", "auto")
    variants = [a[i + 1] for i, x in enumerate(a) if x == "--variant"]
    try:
        (run / "input").mkdir(parents=True, exist_ok=True)
        shutil.copy2(src, run / "input" / src.name)
        cut = run / "cut" / f"{name}.png"
        st = art_cutout.run(src, cut, key=opt("--key", "auto"))
        _art.write_json(run / "cut" / f"{name}.json", st)
        print(f"✅ 去背 key={st.get('key')}，主體 {st.get('subject_share', 0):.0%}" if st["mode"] == "cutout" else "✅ 素材已是透明底")
        frames = run / "frames"
        if frames.exists():
            shutil.rmtree(frames)
        rederive = None
        grid = tuple(int(v) for v in opt("--grid").lower().split("x")) if "--grid" in a else None
        states = opt("--states")
        if mode == "auto":
            rows = art_slice.find_rows(_art.load_rgba(cut), grid=grid)
            mode = "sheet" if sum(len(r) for r in rows) > 1 else "still"
            print(f"   模式 auto → {mode}")
        if mode == "still":
            dkw = dict(states=tuple((states or "idle,hurt,attack,jump,death").split(",")), facing=opt("--facing", "right"), pixel="--pixel" in a,
                       size=int(opt("--size")) if "--size" in a else None, recipes_path=opt("--recipes"))   # 1.1.0：自訂配方（例 recipes/slot-symbol.json）
            m = art_derive.run(cut, frames, name, **dkw)
            rederive = (cut, dkw)
        else:
            sheet_dir = run / "frames-sheet" if "--derive" in a else frames
            if sheet_dir.exists() and sheet_dir != frames:
                shutil.rmtree(sheet_dir)
            m = art_slice.run(cut, sheet_dir, name, art_slice.parse_states(states) if states else None, grid=grid, align=opt("--align", "bottom"))
            if "--pixel" in a:
                m["pixel"] = True; _art.write_json(sheet_dir / "frames.json", m)
            if "--derive" in a:   # 1.2.0：切格（例：游動）＋從第 1 格衍生（例：受擊、死亡）→ 合成一份
                first = next(iter(m["states"].values()))
                still = sheet_dir / next(iter(m["states"])) / (first.get("files") or sorted(p.name for p in (sheet_dir / next(iter(m["states"]))).glob("*.png")))[0]
                derive_dir = run / "frames-derive"
                if derive_dir.exists():
                    shutil.rmtree(derive_dir)
                art_derive.run(still, derive_dir, name, states=tuple(opt("--derive").split(",")), facing=opt("--facing", "right"),
                               pixel="--pixel" in a, recipes_path=opt("--recipes"))
                m = art_merge.run([sheet_dir, derive_dir], frames, name)
        print("✅ 逐格 " + "、".join(f"{k}×{v['frames']}" for k, v in m["states"].items()))
        return _finish(run, frames, st.get("key"), variants, rederive=rederive)
    except (ValueError, FileNotFoundError) as e:
        print(f"❌ {e}")
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
