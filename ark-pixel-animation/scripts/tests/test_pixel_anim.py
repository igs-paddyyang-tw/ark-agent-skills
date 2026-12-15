"""pixel_anim（1.4.0）：一張圖＋動作 → 像素動畫、PixiJS 圖集、AnimatedSprite 示範；每項附反證。

只需要 Pillow＋numpy；PixiJS 解析另需 playwright 與環境變數 ARK_PIXEL_PIXI=<pixi.min.js>（缺了跳過，不是通過）。
"""
from __future__ import annotations

import json
import os
import sys
from pathlib import Path

import pytest

pytest.importorskip("PIL")
np = pytest.importorskip("numpy")
from PIL import Image  # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import pixel_anim as pa  # noqa: E402


def test_motion_frames_integer_palette_and_moving():
    base, pal = pa.demo_source("coin")
    for m in pa.MOTIONS:
        a, pal2 = pa.motion_frames(base, pal, m, 8)
        b, _ = pa.motion_frames(base, pal, m, 8)
        assert len(a) == 8 and all(np.array_equal(x, y) for x, y in zip(a, b)), f"{m} 要確定性"
        assert all(fr.dtype == np.int16 and fr.max() < len(pal2) and fr.min() >= -1 for fr in a), f"{m} 只能是色盤索引"
        assert any(not np.array_equal(a[0], fr) for fr in a[1:]), f"{m} 要真的有動"
        assert all((fr >= 0).sum() >= 4 for fr in a), f"{m} 不能有空白格（翻面側面也要看得到）"
    with pytest.raises(ValueError):
        pa.motion_frames(base, pal, "dance")


def test_wild_demo_word_is_readable_font():
    rows = pa.DEMOS["wild"][1]
    banner = "\n".join(r[4:23] for r in rows[11:16])
    want = ["".join(pa.FONT5[c][y] + "." for c in "WILD")[:-1] for y in range(5)]
    got = [r.replace("4", ".").replace("0", ".").replace("3", "1") for r in banner.split("\n")]
    assert got == want, "WILD 要照 5 列像素字畫，不能手刻成別的字"


def test_image_source_quantizes_without_tracing(tmp_path: Path):
    im = Image.new("RGBA", (40, 40), (0, 0, 0, 0))
    for y in range(8, 32):
        for x in range(8, 32):
            im.putpixel((x, y), (255, 120, 0, 255) if x < 20 else (40, 40, 200, 255))
    im.save(tmp_path / "s.png")
    fr, pal = pa.image_source(tmp_path / "s.png", 12, 8)
    assert fr.shape[0] == 12 and (fr == -1).sum() == 0, "透明邊先裁掉，主體填滿"
    assert len(pal) == 2, "兩種顏色就只留兩色"


def test_build_and_check_with_counterproofs(tmp_path: Path):
    base, pal = pa.demo_source("gem")
    frames, pal2 = pa.motion_frames(base, pal, "bounce", 6)
    m = pa.build(tmp_path, frames, pal2, "bounce", "sym_gem", 10, 6)
    assert m["frames"] == 6 and max(m["checks"]["sheet_size"]) <= pa.MAX_TEXTURE
    assert pa.check(tmp_path) == []
    j = json.loads((tmp_path / "spritesheet.json").read_text(encoding="utf-8"))
    assert j["meta"]["scaleMode"] == "nearest" and len(j["animations"]["sym_gem"]) == 6
    assert (tmp_path / "assetpack" / "sym_gem{tps}").is_dir()
    assert "scaleMode = 'nearest'" in (tmp_path / "demo.html").read_text(encoding="utf-8")
    # 反證：色盤外顏色、缺格、空資料夾
    f0 = tmp_path / m["files"][0]
    im = Image.open(f0).convert("RGBA"); im.putpixel((0, 0), (1, 2, 3, 255)); im.save(f0)
    assert any("色盤外" in p for p in pa.check(tmp_path))
    (tmp_path / m["files"][2]).unlink()
    assert any("缺逐格" in p for p in pa.check(tmp_path))
    empty = tmp_path / "empty"; empty.mkdir()
    assert "範圍是空的" in pa.check(empty)[0]


def test_check_rejects_oversized_sheet(tmp_path: Path):
    base, pal = pa.demo_source("coin")
    frames, pal2 = pa.motion_frames(base, pal, "pulse", 4)
    pa.build(tmp_path, frames, pal2, "pulse", "c", 10, 4)
    Image.new("RGBA", (4100, 10)).save(tmp_path / "spritesheet.png")
    j = json.loads((tmp_path / "spritesheet.json").read_text(encoding="utf-8"))
    j["meta"]["size"] = {"w": 4100, "h": 10}
    (tmp_path / "spritesheet.json").write_text(json.dumps(j), encoding="utf-8")
    assert any("超過 4096" in p for p in pa.check(tmp_path))


@pytest.mark.skipif(not os.environ.get("ARK_PIXEL_PIXI"), reason="沒設 ARK_PIXEL_PIXI —— PixiJS 解析跳過（不是通過）")
def test_pixi_parses_sheet(tmp_path: Path):
    pytest.importorskip("playwright")
    base, pal = pa.demo_source("wild")
    frames, pal2 = pa.motion_frames(base, pal, "win", 8)
    pa.build(tmp_path, frames, pal2, "win", "sym_wild", 10, 6)
    try:
        assert pa.pixi_parse(tmp_path, os.environ["ARK_PIXEL_PIXI"]) == []
    except Exception as e:  # pragma: no cover - 瀏覽器起不來
        if "Executable doesn't exist" in str(e) or "launch" in str(e).lower():
            pytest.skip(f"Chromium 無法啟動：{e}")
        raise
