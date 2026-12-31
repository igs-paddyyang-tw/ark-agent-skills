#!/usr/bin/env python3
"""ark-game-art 回歸測試（不需 pytest；python scripts/tests/test_art.py）

T1 CLI 契約：每支 art_*.py `--help` exit 0，且 help 守衛先於第三方 import（沒裝 Pillow 也看得到用法）
T2 still 路徑：綠幕立繪 → 5 狀態 34 格，QA pass，重跑逐位元組相同（決定性）
T3 sheet 路徑：洋紅連續圖 → walk×4；--states 格數不符 → exit 2（不硬湊）
T4 白底去背：主體內的白色高光不被挖掉
T5 換色：only-hue 只動橘色，藍圍巾像素不變
T6 守門：圖集被改 → QA-01 P0；塞回 key 色 → QA-04 P1
T7 配方：art_run --recipes recipes/slot-symbol.json → idle／win／land 三狀態 QA pass；不存在的狀態 → exit 2
T8 合併：連續圖 walk×4 ＋ --derive hit,dying,death（recipes/fish.json）→ 一份圖集四狀態 QA pass、dying 循環；art_merge 狀態名重複 → exit 2
T9 依輪廓切：交錯排列的 6 個角色（投影切格會黏成一格）→ art_split 切出 6 個、列欄正確；--min-px 過大 → exit 2
T11 效能改寫等價：半透明像素換色＝整張計算；低壓縮中間檔像素相同（在 T6 之前跑）
T10 生物配方：recipes/fish.json 全部狀態一份圖集 QA pass；split 參數真的一分為二（alpha 欄投影兩段）；
    art_prompt 生物動作：crab_walk 提詞為俯視＋蟹腳動作，walk 仍側視
"""
import ast, shutil, subprocess, sys, tempfile
from pathlib import Path

if __name__ == "__main__" and {"-h", "--help"} & set(sys.argv[1:]):
    print(__doc__); raise SystemExit(0)

ROOT = Path(__file__).resolve().parent.parent.parent
S = ROOT / "scripts"
CLIS = sorted(p.name for p in S.glob("art_*.py"))
STD = set(getattr(sys, "stdlib_module_names", ())) | {"__future__", "_art"} | {p.stem for p in S.glob("art_*.py")}
fails: list[str] = []
ok = lambda cond, msg: fails.append(msg) if not cond else None
sh = lambda *a: subprocess.run([sys.executable, *map(str, a)], capture_output=True, text=True, cwd=ROOT)

# T1
for name in CLIS:
    r = sh(S / name, "--help")
    ok(r.returncode == 0 and "Usage" in r.stdout, f"T1 {name}: --help exit {r.returncode}")
    tree = ast.parse((S / name).read_text(encoding="utf-8"))
    guard = next((n.lineno for n in ast.walk(tree) if isinstance(n, ast.Set) and {"-h", "--help"} <= {c.value for c in n.elts if isinstance(c, ast.Constant)}), None)
    third = None
    for n in tree.body:
        mods = [x.name for x in n.names] if isinstance(n, ast.Import) else ([n.module] if isinstance(n, ast.ImportFrom) and n.level == 0 and n.module else [])
        if any(m.split(".")[0] not in STD for m in mods):
            third = n.lineno; break
    ok(third is None or (guard is not None and guard < third), f"T1 {name}: 第三方 import L{third} 先於 help 守衛")

sys.path.insert(0, str(S))
import numpy as np
import _art

tmp = Path(tempfile.mkdtemp(prefix="arkart-"))
try:
    mat = tmp / "material"
    ok(sh(ROOT / "examples/make_sample.py", mat).returncode == 0, "範例素材產生失敗")

    # T2
    r = sh(S / "art_run.py", mat / "kitsu-still-green.png", "--run", tmp / "a", "--name", "kitsu", "--size", "96")
    ok(r.returncode == 0, f"T2 still exit {r.returncode}: {r.stdout[-300:]}")
    man = _art.read_json(tmp / "a/atlas/manifest.json") or {}
    ok(sum(s["frames"] for s in man.get("states", {}).values()) == 34 and len(man.get("states", {})) == 5, "T2 狀態／格數不對")
    ok((_art.read_json(tmp / "a/atlas/qa/qa-report.json") or {}).get("verdict") == "pass", "T2 QA 未 pass")
    sh(S / "art_run.py", mat / "kitsu-still-green.png", "--run", tmp / "b", "--name", "kitsu", "--size", "96")
    ok((tmp / "a/atlas/kitsu.png").read_bytes() == (tmp / "b/atlas/kitsu.png").read_bytes(), "T2 同輸入兩次圖集位元組不同（失去決定性）")
    ok((tmp / "a/input/kitsu-still-green.png").read_bytes() == (mat / "kitsu-still-green.png").read_bytes(), "T2 input/ 與原素材不同")

    # T3
    r = sh(S / "art_run.py", mat / "kitsu-walk-magenta.png", "--run", tmp / "w", "--name", "kitsu", "--states", "walk:4")
    ok(r.returncode == 0 and (_art.read_json(tmp / "w/atlas/manifest.json") or {}).get("states", {}).get("walk", {}).get("frames") == 4, "T3 sheet walk×4 失敗")
    r = sh(S / "art_run.py", mat / "kitsu-walk-magenta.png", "--run", tmp / "w2", "--name", "kitsu", "--states", "walk:5")
    ok(r.returncode == 2 and "格數不符" in r.stdout and not (tmp / "w2/atlas").exists(), "T3 格數不符應 exit 2 且不產圖集")

    # T4
    ok(sh(S / "art_cutout.py", mat / "kitsu-white.png", "--out", tmp / "white.png").returncode == 0, "T4 白底去背失敗")
    w = _art.load_rgba(tmp / "white.png")
    hi = (w[..., :3].min(axis=2) > 245) & (w[..., 3] == 255)
    ok(hi.sum() > 20, f"T4 主體內白色高光被挖掉（剩 {int(hi.sum())} px）")
    ok(w[0, 0, 3] == 0 and w[-1, -1, 3] == 0, "T4 白底角落未清")

    # T5
    r = sh(S / "art_recolor.py", tmp / "w/frames", "--name", "ice", "--out", tmp / "ice", "--hue", "170", "--only-hue", "10-50")
    ok(r.returncode == 0, "T5 換色失敗")
    a0 = _art.load_rgba(tmp / "w/frames/walk/kitsu_walk_00.png"); a1 = _art.load_rgba(tmp / "ice/walk/ice_walk_00.png")
    scarf = np.linalg.norm(a0[..., :3].astype(float) - np.array([58, 120, 220]), axis=2) < 12
    body = np.linalg.norm(a0[..., :3].astype(float) - np.array([255, 138, 60]), axis=2) < 12
    ok(scarf.sum() > 50 and (a0[scarf] == a1[scarf]).all(), "T5 藍圍巾被動到")
    ok(body.sum() > 50 and (a1[body][:, 2] > a1[body][:, 0]).all(), "T5 橘色身體沒有變成冷色")
    ok((a0[..., 3] == a1[..., 3]).all(), "T5 alpha 被改")

    # T7
    r = sh(S / "art_run.py", mat / "kitsu-still-green.png",
           "--run", tmp / "r7", "--name", "sym", "--size", "96", "--states", "idle,win,land", "--recipes", ROOT / "recipes/slot-symbol.json")
    m7 = _art.read_json(tmp / "r7/atlas/manifest.json") or {}
    ok(r.returncode == 0 and sorted(m7.get("states", {})) == ["idle", "land", "win"], f"T7 配方三狀態應 QA pass（exit {r.returncode}）")
    ok(m7.get("states", {}).get("win", {}).get("frames") == 10 and m7["states"]["win"].get("loop") is False, "T7 win 應 10 格、不循環")
    r = sh(S / "art_run.py", mat / "kitsu-still-green.png", "--run", tmp / "r7b", "--name", "sym", "--states", "idle,nope",
           "--recipes", ROOT / "recipes/slot-symbol.json")
    ok(r.returncode == 2, f"T7 未知狀態應 exit 2（exit {r.returncode}）")

    # T8
    r = sh(S / "art_run.py", mat / "kitsu-walk-magenta.png", "--run", tmp / "r8", "--name", "kw", "--states", "walk:4",
           "--derive", "hit,dying,death", "--recipes", ROOT / "recipes/fish.json")
    m8 = _art.read_json(tmp / "r8/atlas/manifest.json") or {}
    ok(r.returncode == 0 and sorted(m8.get("states", {})) == ["death", "dying", "hit", "walk"], f"T8 合併應一份圖集四狀態（exit {r.returncode}）")
    ok(m8.get("states", {}).get("dying", {}).get("loop") is True, "T8 dying（瀕死）應循環")
    r = sh(S / "art_merge.py", tmp / "r8/frames-sheet", tmp / "r8/frames-sheet", "--out", tmp / "r8/dup")
    ok(r.returncode == 2 and "同時出現" in r.stdout, f"T8 狀態名重複應 exit 2（exit {r.returncode}）")

    # T9
    from PIL import Image, ImageDraw
    sheet = Image.new("RGB", (260, 150), (0, 255, 0)); dr = ImageDraw.Draw(sheet)
    for r in range(2):
        for c in range(3):
            x, y = 30 + c * 80 + (r * 25), 35 + r * 60 + (c * 12)          # 交錯：列與欄的投影都會重疊
            dr.ellipse((x - 24, y - 20, x + 24, y + 20), fill=(220, 60 + 40 * c, 40 + 80 * r), outline=(30, 20, 20), width=3)
    sheet.save(tmp / "grid.png")
    r = sh(S / "art_slice.py", tmp / "grid.png", "--out", tmp / "r9s", "--name", "g", "--state", "all")
    r = sh(S / "art_split.py", tmp / "grid.png", "--out", tmp / "r9", "--key", "#00FF00", "--min-px", "200")
    j9 = _art.read_json(tmp / "r9/split.json") or {}
    ok(r.returncode == 0 and j9.get("count") == 6, f"T9 應切出 6 個（exit {r.returncode}，{j9.get('count')}）")
    ok(sorted((i["row"], i["col"]) for i in j9.get("items", [])) == [(1, 1), (1, 2), (1, 3), (2, 1), (2, 2), (2, 3)], "T9 列欄應為 2×3")
    r = sh(S / "art_split.py", tmp / "grid.png", "--out", tmp / "r9b", "--key", "#00FF00", "--min-px", "999999")
    ok(r.returncode == 2, f"T9 切不出任何角色應 exit 2（exit {r.returncode}）")

    # T10
    fish_states = list(_art.read_json(ROOT / "recipes/fish.json"))
    r = sh(S / "art_run.py", mat / "kitsu-still-green.png", "--run", tmp / "r10", "--name", "fx", "--size", "64",
           "--states", ",".join(fish_states), "--recipes", ROOT / "recipes/fish.json")
    m10 = _art.read_json(tmp / "r10/atlas/manifest.json") or {}
    ok(r.returncode == 0 and list(m10.get("states", {})) == fish_states, f"T10 fish.json {len(fish_states)} 狀態應一份圖集 QA pass（exit {r.returncode}）")
    import art_derive
    from PIL import Image
    blob = Image.new("RGBA", (40, 40), (0, 0, 0, 0)); Image.Image.paste(blob, (200, 80, 40, 255), (4, 4, 36, 36))
    runs = lambda p: (lambda c: sum(1 for i in range(1, len(c)) if c[i] and not c[i - 1]) + int(bool(c[0])))(
        list((art_derive.render_frame(blob, p, 1, False, 140, (70, 100))[..., 3].max(axis=0) > 128)))
    ok(runs({}) == 1 and runs({"split": 0.85, "sx": 0.7}) == 2, f"T10 split 應一分為二（split 0 → {runs({})} 段、0.85＋sx 0.7 → {runs({'split': 0.85, 'sx': 0.7})} 段）")
    sh(S / "art_prompt.py", mat / "kitsu-still-green.png", "--run", tmp / "r10p", "--name", "c", "--states", "crab_walk:6,walk:4", "--facing", "up")
    pc = (tmp / "r10p/prompts/crab_walk.txt").read_text(encoding="utf-8") if (tmp / "r10p/prompts/crab_walk.txt").exists() else ""
    pw = (tmp / "r10p/prompts/walk.txt").read_text(encoding="utf-8") if (tmp / "r10p/prompts/walk.txt").exists() else ""
    ok("top-down view" in pc and "walking legs" in pc and "side view" in pw, "T10 crab_walk 提詞應俯視＋蟹腳動作、walk 仍側視")

    # T11（1.8.0 效能改寫的等價性）：只算看得到的像素，結果要與整張都算相同；中間檔低壓縮不改像素
    import art_recolor
    rng = np.random.default_rng(7)
    t = rng.integers(0, 256, (90, 120, 4), dtype=np.uint8); t[:, :50, 3] = 0; t[:, 50:70, 3] = rng.integers(1, 9, (90, 20))
    full = t.copy(); full[..., 3] = 255
    vis = t[..., 3] > 0
    for kw in ({"hue": 170, "only_hue": (10, 50)}, {"hue": -75, "only_hue": (340, 60), "sat": 1.3, "val": 0.8}, {"cmap": {"#FF8A3C": "#4CC3FF"}, "tol": 120, "protect": ("#FFFFFF",)}):
        got, ref = art_recolor.recolor(t, **kw), art_recolor.recolor(full, **kw)
        ok((got[vis][:, :3] == ref[vis][:, :3]).all() and (got[..., 3] == t[..., 3]).all(), f"T11 半透明像素換色結果與整張計算不同：{kw}")
        ok((ref[vis][:, :3] != t[vis][:, :3]).any(), f"T11 測資沒有任何像素被換色（等於沒驗）：{kw}")
    _art.save_rgba(t, tmp / "t11a.png"); _art.save_rgba(t, tmp / "t11b.png", fast=True)
    a, b = _art.load_rgba(tmp / "t11a.png"), _art.load_rgba(tmp / "t11b.png")
    ok((a == b).all() and (a[vis] == t[vis]).all() and not a[~vis].any(), "T11 存檔後像素改變，或全透明像素帶殘色")

    # T6
    d = tmp / "a/atlas"
    img = _art.load_rgba(d / "kitsu.png"); img[4:20, 4:20] = (0, 255, 0, 255)
    _art.save_rgba(img, d / "kitsu.png")
    r = sh(S / "art_qa.py", d)
    ok(r.returncode == 2 and "QA-01" in r.stdout, "T6 圖集被改應 QA-01 P0")
    man = _art.read_json(d / "manifest.json"); man["atlas"]["sha256"] = _art.sha256_file(d / "kitsu.png"); _art.write_json(d / "manifest.json", man)
    r = sh(S / "art_qa.py", d)
    ok(r.returncode == 1 and "QA-04" in r.stdout, f"T6 key 色殘留應 QA-04 P1（exit {r.returncode}）")
finally:
    shutil.rmtree(tmp, ignore_errors=True)

print("❌ 失敗：\n   " + "\n   ".join(fails) if fails else f"✅ ark-game-art 測試通過（T1–T11，{len(CLIS)} 支 CLI）")
raise SystemExit(1 if fails else 0)
