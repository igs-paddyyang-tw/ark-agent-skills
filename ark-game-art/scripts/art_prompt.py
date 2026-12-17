#!/usr/bin/env python3
"""art_prompt.py — AI 狀態列準備：一張立繪 → 每個狀態一份產圖提詞＋版面導引圖（產圖本身交給你手上的影像模型）

Usage:
    python art_prompt.py <立繪.png> --run <run_dir> --name <id> --states walk:6,attack:5,cast:4
                         [--key auto|green|magenta|blue|cyan] [--style "厚塗卡通"] [--facing right] [--cell 256]

為什麼要這步：直接叫影像模型畫「sprite sheet」會得到每格臉不一樣、背景去不掉、姿勢互相重疊的圖。
這裡把成功條件寫死在提詞與導引圖上——**一次只產一個狀態的一橫列**、純色 key 底、等距格、腳踩同一條線、以立繪鎖定身分。

產出（<run_dir>/）：
    art-request.json          key、格子、各狀態格數與動作描述（之後 art_run.py --from-raw 讀它）
    ref/base.png              去背後的立繪（當身分參考圖一起丟給模型）
    guides/<state>.png        版面導引：key 色底、N 個等距格、地面線、第 1 格放立繪當比例參考
    prompts/<state>.txt       英文提詞（影像模型對英文最穩）；每列一份
接著：
    用任何影像模型（可吃參考圖者）以 ref/base.png＋guides/<state>.png 為參考、prompts/<state>.txt 為提詞，
    產出存成 <run_dir>/raw/<state>.png → python art_run.py --from-raw <run_dir>

key 選法：auto 會量立繪的顏色，挑離主體最遠的 key（橘紅粉紫角色 → 綠；綠色角色 → 洋紅）。
exit：0 成功；2 輸入錯
"""
import sys

if __name__ == "__main__" and ({"-h", "--help"} & set(sys.argv[1:]) or len(sys.argv) < 2):
    print(__doc__ or "")
    raise SystemExit(0)

from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

sys.path.insert(0, str(Path(__file__).resolve().parent))
import _art  # noqa: E402

MOTIONS = {
    "idle": "a subtle idle breathing cycle: chest rises and falls, tiny head bob, feet planted",
    "walk": "a walk cycle: contact, down, passing, up poses alternating legs, arms swing opposite to legs, last pose flows back into the first",
    "run": "a run cycle: strong forward lean, airborne poses between contacts, arms pumping, last pose flows back into the first",
    "attack": "one melee attack: wind-up, fast strike at full extension, follow-through, recover to the starting stance",
    "cast": "a spell cast: gather energy, raise arm, release with a burst pose, settle back",
    "hurt": "a hit reaction: recoil backward, flinch, recover to stance",
    "jump": "a jump: crouch anticipation, take-off stretch, apex, fall, landing squash, recover",
    "death": "a defeat: stagger, fall backward, lie on the ground in the last pose",
    "win": "a victory pose sequence: small hop, arm raised, hold a cheerful pose",
    # 1.5.0 生物（部件各自動，衍生做不到的才走這裡）
    "swim": "a fish swim cycle seen from the side: body bends in an S-curve, tail fin sweeps up and down, pectoral fins flutter, last pose flows back into the first",
    "crab_walk": "a crab sidestep cycle seen from above: the walking legs on each side move in alternating pairs, claws raised and bobbing slightly, body stays level, last pose flows back into the first",
    "pulse": "a jellyfish or octopus swim pulse: bell or mantle contracts, tentacles trail and curl, then the body expands and tentacles spread, last pose flows back into the first",
    "flap": "a manta ray glide: both wing fins sweep up together then down together in a smooth wave from front to tip, tail trailing, last pose flows back into the first",
    "paddle": "a sea turtle swim cycle: front flippers sweep down and back in a slow power stroke then recover forward, rear flippers steer, shell stays level, last pose flows back into the first",
}
VIEWS = {"crab_walk": "top-down view"}      # 1.5.0：蟹類素材朝上、俯視；其餘側視

TEMPLATE = """Draw ONE horizontal strip containing exactly {n} poses of the SAME character shown in the reference image.
Action: {motion}
Layout rules (follow the layout guide image exactly):
- exactly {n} poses, left to right, in time order, evenly spaced, one pose per guide cell, never overlapping, nothing crossing cell borders
- every pose the same scale as the reference; feet (or lowest point) resting on the baseline shown in the guide
- the character faces {facing} in every pose; {view}; full body visible with a small margin
Identity lock (do not redesign): same face, same proportions, same outfit, same colours, same line weight and shading style as the reference{style}.
Background: one flat solid {key_name} colour {key_hex} everywhere, no gradient, no texture, no floor, no shadow on the background.
The character must not contain {key_name} or colours close to it.
Do not draw: text, numbers, labels, borders, grid lines, speech bubbles, extra characters, props not in the reference, motion blur, glow touching the background.
"""


def run(src, run_dir, name, states, key="auto", style=None, facing="right", cell=256) -> dict:
    run_dir = Path(run_dir)
    arr = _art.load_rgba(src)
    cut, st = _art.cutout(arr)
    bb = _art.alpha_bbox(cut)
    base = cut[bb[1]:bb[3], bb[0]:bb[2]]
    _art.save_rgba(base, run_dir / "ref" / "base.png")
    scores = {}
    if key == "auto":
        key, scores = _art.choose_key(base)
    krgb = _art.parse_hex(key)
    if scores and scores.get(key, 999) < 90:
        print(f"⚠️  沒有任何 key 離主體夠遠（最佳 {key} 只有 {scores[key]}）；產圖後請特別看邊緣與近 key 色部位")
    req = {"name": name, "source": str(src), "key": _art.to_hex(krgb), "key_name": key, "key_scores": scores, "cell": cell,
           "facing": facing, "style": style, "states": {}}
    bimg = Image.fromarray(base, "RGBA")
    scale = min((cell * 0.78) / bimg.width, (cell * 0.78) / bimg.height)
    ref = bimg.resize((max(1, round(bimg.width * scale)), max(1, round(bimg.height * scale))), Image.LANCZOS)
    baseline = int(cell * 0.9)
    for sname, n in states:
        motion = MOTIONS.get(sname, f"a '{sname}' action sequence, readable key poses in time order")
        g = Image.new("RGBA", (cell * n, cell), (*krgb, 255))
        d = ImageDraw.Draw(g)
        line = tuple(int(v * 0.72) for v in krgb)
        for i in range(n):
            d.rectangle([i * cell + 6, 6, (i + 1) * cell - 7, cell - 7], outline=line, width=2)
        d.line([0, baseline, cell * n, baseline], fill=line, width=2)
        g.alpha_composite(ref, ((cell - ref.width) // 2, baseline - ref.height))
        (run_dir / "guides").mkdir(parents=True, exist_ok=True)
        g.convert("RGB").save(run_dir / "guides" / f"{sname}.png")
        (run_dir / "prompts").mkdir(parents=True, exist_ok=True)
        (run_dir / "prompts" / f"{sname}.txt").write_text(TEMPLATE.format(
            n=n, motion=motion, facing=facing, view=VIEWS.get(sname, "side view"), key_name=key, key_hex=_art.to_hex(krgb), style=f"; overall style: {style}" if style else ""), encoding="utf-8")
        req["states"][sname] = {"frames": n, "motion": motion, "raw": f"raw/{sname}.png"}
    (run_dir / "raw").mkdir(parents=True, exist_ok=True)
    _art.write_json(run_dir / "art-request.json", req)
    return req


def main() -> int:
    a = sys.argv[1:]
    opt = lambda n, d=None: a[a.index(n) + 1] if n in a else d
    if "--states" not in a or "--run" not in a:
        print("❌ 需要 --run 與 --states（例 walk:6,attack:5）")
        return 2
    try:
        states = [(p.split(":")[0].strip(), int(p.split(":")[1])) for p in opt("--states").split(",")]
        req = run(a[0], opt("--run"), opt("--name", Path(a[0]).stem), states, opt("--key", "auto"), opt("--style"), opt("--facing", "right"), int(opt("--cell", 256)))
    except (ValueError, FileNotFoundError, IndexError) as e:
        print(f"❌ {e}")
        return 2
    print(f"✅ 產圖準備：key {req['key_name']} {req['key']}，" + "、".join(f"{k}×{v['frames']}" for k, v in req["states"].items()))
    print(f"   每列：參考圖 ref/base.png＋guides/<state>.png，提詞 prompts/<state>.txt → 存 raw/<state>.png → art_run.py --from-raw {opt('--run')}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
