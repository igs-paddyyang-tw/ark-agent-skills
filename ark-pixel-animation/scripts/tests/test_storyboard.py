"""圖檔軌（1.2）：storyboard_to_pixel 連續圖 → 像素動畫產物；每項附反證。

只需要 Pillow＋numpy（不開瀏覽器）。測試圖在測試中合成（不放二進位樣本檔）。
"""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import pytest

pytest.importorskip("PIL")
np = pytest.importorskip("numpy")
from PIL import Image, ImageDraw  # noqa: E402

SKILL = Path(__file__).resolve().parents[2]
SCRIPT = SKILL / "scripts" / "storyboard_to_pixel.py"
sys.path.insert(0, str(SKILL / "scripts"))
import sheet_export  # noqa: E402


def board(path: Path, cols=4, rows=1, scene=False, cw=160, ch=160) -> Path:
    """每格一個會動的橘色角色（深色眼睛）＋左上角格號方塊；scene=True 加條紋背景與白色分隔線"""
    im = Image.new("RGB", (cols * cw, rows * ch), (250, 248, 242))
    d = ImageDraw.Draw(im)
    for n in range(cols * rows):
        x0, y0 = (n % cols) * cw, (n // cols) * ch
        if scene:
            for k in range(0, ch, 20):
                d.rectangle([x0, y0 + k, x0 + cw, y0 + k + 20], fill=(60, 80, 130) if (k // 20) % 2 else (40, 60, 110))
            d.rectangle([x0, y0, x0 + cw - 1, y0 + ch - 1], outline=(252, 252, 250), width=3)
        ox, oy = x0 + 80 + (n % 3 - 1) * 8, y0 + 90 + (n % 2) * 6
        d.ellipse([ox - 36, oy - 44, ox + 36, oy + 44], fill=(230, 150, 60))
        d.ellipse([ox - 14, oy - 20, ox - 4, oy - 8], fill=(30, 30, 40))
        d.rectangle([ox - 30 + n * 3, oy + 40, ox - 14 + n * 3, oy + 56], fill=(120, 70, 30))
        if not scene:
            d.rectangle([x0 + 10, y0 + 10, x0 + 18, y0 + 18], fill=(40, 40, 40))
    im.save(path)
    return path


def run(img: Path, out: Path, *args: str):
    r = subprocess.run([sys.executable, str(SCRIPT), str(img), "--out", str(out), *args], capture_output=True, text=True)
    rep = json.loads((out / "report.json").read_text(encoding="utf-8")) if (out / "report.json").exists() else None
    return r, rep


def test_solid_background_auto_grid_key_matte(tmp_path):
    r, rep = run(board(tmp_path / "a.png"), tmp_path / "o")
    assert r.returncode == 0, r.stderr
    assert rep["grid"] == "4x1" and rep["grid_auto"] and rep["matte"] == "key" and rep["frames"] == 4
    w, h = map(int, rep["canvas"].split("x"))
    assert h == 50, "預設角色高 48＋上下各 1px"
    assert rep["checks"]["svg_roundtrip_exact"] and rep["checks"]["in_palette"]
    assert "#282828" not in rep["palette"], "格號方塊不該進色盤（小雜物要丟掉）"
    for f in sorted((tmp_path / "o" / "frames").glob("*.png")):
        a = np.asarray(Image.open(f))
        assert a.shape == (h, w, 4) and set(np.unique(a[..., 3])) <= {0, 255}, "alpha 只能是 0／255"
        assert (a[0, :, 3] == 0).all(), "去背後最上列應該透明"
    sheet = json.loads((tmp_path / "o" / "spritesheet.json").read_text(encoding="utf-8"))
    assert sheet["animations"]["loop"] == list(sheet["frames"]) and sheet["meta"]["scaleMode"] == "nearest"
    assert Image.open(tmp_path / "o" / "spritesheet.png").size == (sheet["meta"]["size"]["w"], sheet["meta"]["size"]["h"])


def test_scene_background_uses_separators_and_can_keep_scene(tmp_path):
    img = board(tmp_path / "s.png", cols=2, rows=2, scene=True)
    r, rep = run(img, tmp_path / "o", "--matte", "none")
    assert r.returncode == 0, r.stderr
    assert rep["grid"] == "2x2" and rep["matte"] == "none" and rep["align"] == "cell"
    assert rep["canvas"].endswith("x96"), "場景模式預設整格高 96"
    a = np.asarray(Image.open(sorted((tmp_path / "o" / "frames").glob("*.png"))[0]))
    assert (a[..., 3] == 255).all(), "場景模式不去背"
    r2, rep2 = run(img, tmp_path / "o2")                                     # 反證：auto 不會把場景圖當純色底
    assert rep2["matte"] in ("grabcut", "none")


def test_no_gutter_image_is_rejected_and_explicit_grid_overrides(tmp_path):
    flat = tmp_path / "f.png"
    Image.new("RGB", (200, 200), (200, 200, 200)).save(flat)
    r, rep = run(flat, tmp_path / "o")
    assert r.returncode == 1 and rep is None and "格數" in r.stderr              # 反證：偵測不到要明說，不產半套
    r, rep = run(board(tmp_path / "a.png"), tmp_path / "o3", "--cols", "2", "--rows", "1", "--matte", "none")
    assert rep["grid"] == "2x1" and rep["grid_auto"] is False and rep["frames"] == 2


def test_order_fps_and_warnings(tmp_path):
    img = board(tmp_path / "a.png")
    _, rep = run(img, tmp_path / "o", "--order", "1,2,3,4,3,2", "--fps", "10", "--name", "walk")
    assert rep["frames"] == 6 and rep["duration"] == 0.6 and not any("FPS" in w for w in rep["warnings"])
    assert (tmp_path / "o" / "frames" / "walk_06.png").exists()
    _, rep = run(img, tmp_path / "o4", "--order", "1,1,2", "--fps", "4")
    assert any("完全相同" in w for w in rep["warnings"]) and any("FPS" in w for w in rep["warnings"])


def test_deterministic_and_vector_matches_frames(tmp_path):
    img = board(tmp_path / "a.png")
    run(img, tmp_path / "o1"); run(img, tmp_path / "o2")
    for name in ("spritesheet.png", "anim.svg", "preview.html", "spritesheet.json"):
        assert (tmp_path / "o1" / name).read_bytes() == (tmp_path / "o2" / name).read_bytes(), f"{name} 兩次輸出不同"
    fr = np.array([[0, 0, -1, 1], [1, -1, 1, 1]], dtype=np.int16)
    paths = sheet_export.frame_paths(fr)
    assert np.array_equal(sheet_export.paths_to_frame(paths, fr.shape), fr)
    paths[0] = paths[0].replace("M0 0h2", "M0 0h3")                              # 反證：路徑改壞就對不回來
    assert not np.array_equal(sheet_export.paths_to_frame(paths, fr.shape), fr)
    svg = (tmp_path / "o1" / "anim.svg").read_text(encoding="utf-8")
    assert "crispEdges" in svg and "<image" not in svg and "<script" not in svg
