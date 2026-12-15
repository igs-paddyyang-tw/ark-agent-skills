#!/usr/bin/env python3
"""make_sample.py — 產生範例素材（程式畫的原創角色「橘丸」，無版權疑慮；4 倍超取樣所以邊緣有抗鋸齒，能驗到軟邊去背）

Usage:
    python examples/make_sample.py [輸出目錄=examples/material]

產出：
    kitsu-still-green.png    256×256 立繪，綠幕底      → still 路徑（衍生 idle/hurt/attack/jump/death）
    kitsu-walk-magenta.png   4 格走路連續圖，洋紅底    → sheet 路徑（切格）
    kitsu-white.png          同一張立繪，白底          → 非 chroma 底的去背
"""
import sys

if __name__ == "__main__" and {"-h", "--help"} & set(sys.argv[1:]):
    print(__doc__ or "")
    raise SystemExit(0)

import math
from pathlib import Path

from PIL import Image, ImageDraw

S = 4  # 超取樣倍率
OUT = (38, 30, 44)
ORANGE, CREAM, SCARF, FLAME, EYE = (255, 138, 60), (255, 232, 196), (58, 120, 220), (255, 214, 64), (30, 26, 40)


def draw(size=256, bg=(0, 255, 0), leg=0.0, bob=0.0) -> Image.Image:
    W = size * S
    im = Image.new("RGB", (W, W), bg)
    d = ImageDraw.Draw(im)
    u = W / 256.0
    ox, oy = 128 * u, (150 - bob * 5) * u
    P = lambda x, y: (ox + x * u, oy + y * u)
    box = lambda x0, y0, x1, y1: [*P(x0, y0), *P(x1, y1)]
    lw = int(5 * u)
    # 尾巴＋火苗
    d.ellipse(box(-92, -18, -40, 34), fill=ORANGE, outline=OUT, width=lw)
    d.polygon([P(-98, -8), P(-84, -46), P(-66, -10)], fill=FLAME, outline=OUT)
    # 腳（走路時前後擺）
    for sx, ph in ((-26, leg), (26, -leg)):
        fx = sx + ph * 16
        d.rounded_rectangle(box(fx - 14, 44, fx + 14, 44 + 34 - abs(ph) * 6), radius=int(10 * u), fill=ORANGE, outline=OUT, width=lw)
    # 身體、肚子
    d.ellipse(box(-62, -58, 62, 62), fill=ORANGE, outline=OUT, width=lw)
    d.ellipse(box(-36, -6, 36, 54), fill=CREAM)
    # 耳朵
    for s in (-1, 1):
        d.polygon([P(s * 50, -40), P(s * 58, -92), P(s * 18, -58)], fill=ORANGE, outline=OUT)
        d.polygon([P(s * 46, -50), P(s * 52, -78), P(s * 30, -58)], fill=CREAM)
    # 圍巾
    d.rounded_rectangle(box(-58, 2, 58, 22), radius=int(9 * u), fill=SCARF, outline=OUT, width=lw)
    d.polygon([P(34, 20), P(60, 52), P(40, 56), P(24, 22)], fill=SCARF, outline=OUT)
    # 臉
    for s in (-1, 1):
        d.ellipse(box(s * 24 - 9, -30, s * 24 + 9, -8), fill=EYE)
        d.ellipse(box(s * 24 - 4, -27, s * 24 + 2, -20), fill=(255, 255, 255))
    d.ellipse(box(-6, -10, 6, -2), fill=EYE)
    return im.resize((size, size), Image.LANCZOS)


def main() -> int:
    out = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parent / "material"
    out.mkdir(parents=True, exist_ok=True)
    draw(bg=(0, 255, 0)).save(out / "kitsu-still-green.png")
    draw(bg=(255, 255, 255)).save(out / "kitsu-white.png")
    strip = Image.new("RGB", (192 * 4, 192), (255, 0, 255))
    for i in range(4):
        t = i / 4
        fr = draw(size=192, bg=(255, 0, 255), leg=math.sin(math.tau * t), bob=abs(math.sin(math.tau * t)))
        strip.paste(fr, (i * 192, 0))
    strip.save(out / "kitsu-walk-magenta.png")
    print(f"✅ 範例素材 3 張 → {out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
