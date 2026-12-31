"""_art.py — ark-game-art 共用影像函式（非 CLI；各 art_*.py 匯入）。

原創實作。去背流程的觀念（邊框取 key、硬切＋軟邊 unmix、despill、失敗即擋）參考開源專案
aldegad/sprite-gen（Apache-2.0）的公開文件，未複製其程式碼；見 references/credits.md。
"""
from __future__ import annotations

import functools
import hashlib
import json
import os
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
from PIL import Image

VERSION = "1.0.0"
CHROMA_CANDIDATES = {"green": (0, 255, 0), "magenta": (255, 0, 255), "blue": (0, 0, 255), "cyan": (0, 255, 255)}


def pmap(fn, items) -> list:
    """逐格工作多執行緒跑（Pillow／NumPy 的重活會放開 GIL），回傳順序同輸入；最多 8 條，不佔滿機器。"""
    items = list(items)
    n = min(8, os.cpu_count() or 1, len(items))
    if n <= 1:
        return [fn(x) for x in items]
    with ThreadPoolExecutor(n) as ex:
        return list(ex.map(fn, items))


# ── 基本 I/O ────────────────────────────────────────────────
def parse_hex(s: str) -> tuple[int, int, int]:
    s = s.strip().lstrip("#")
    if s.lower() in CHROMA_CANDIDATES:
        return CHROMA_CANDIDATES[s.lower()]
    if len(s) != 6:
        raise ValueError(f"顏色需為 #RRGGBB 或 green/magenta/blue/cyan：{s}")
    return int(s[0:2], 16), int(s[2:4], 16), int(s[4:6], 16)


def to_hex(rgb) -> str:
    return "#%02X%02X%02X" % tuple(int(round(float(v))) for v in rgb[:3])


def load_rgba(path) -> np.ndarray:
    return np.array(Image.open(path).convert("RGBA"), dtype=np.uint8)


def save_rgba(arr: np.ndarray, path, fast: bool = False) -> None:
    """存檔前把 alpha=0 的 RGB 清成 0：線性取樣時不會把殘色滲進邊緣（暗邊／亮邊）。

    fast=True：各站之間傳遞的中間檔用（低壓縮：像素相同、寫得快、檔案較大）；圖集等交付物維持最佳壓縮。
    """
    out = arr * (arr[..., 3:4] > 0)
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    Image.fromarray(out, "RGBA").save(path, **({"compress_level": 1} if fast else {"optimize": True}))


def read_json(path, default=None):
    p = Path(path)
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else default


def write_json(path, data) -> None:
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    Path(path).write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")


def sha256_file(path) -> str:
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def alpha_bbox(arr: np.ndarray, thr: int = 8):
    m = arr[..., 3] > thr
    ys = np.flatnonzero(m.any(axis=1))
    if len(ys) == 0:
        return None
    xs = np.flatnonzero(m.any(axis=0))
    return int(xs.min()), int(ys.min()), int(xs.max()) + 1, int(ys.max()) + 1


# ── 形態學（scipy 有就用，沒有退回 numpy） ─────────────────────
def dilate(mask: np.ndarray, n: int) -> np.ndarray:
    m = mask.copy()
    for _ in range(max(0, n)):
        g = m.copy()
        g[1:, :] |= m[:-1, :]; g[:-1, :] |= m[1:, :]; g[:, 1:] |= m[:, :-1]; g[:, :-1] |= m[:, 1:]
        m = g
    return m


def label_regions(mask: np.ndarray):
    """回傳 (labels, n)。8 連通。"""
    try:
        from scipy import ndimage
        return ndimage.label(mask, structure=np.ones((3, 3), dtype=bool))
    except Exception:  # 無 scipy：以反覆擴張做洪水填充（慢但正確）
        labels = np.zeros(mask.shape, dtype=np.int32)
        n = 0
        rest = mask.copy()
        while rest.any():
            n += 1
            y, x = np.argwhere(rest)[0]
            seed = np.zeros_like(mask); seed[y, x] = True
            while True:
                grow = dilate(seed, 1)
                grow[1:, 1:] |= seed[:-1, :-1]; grow[:-1, :-1] |= seed[1:, 1:]
                grow[1:, :-1] |= seed[:-1, 1:]; grow[:-1, 1:] |= seed[1:, :-1]
                grow &= mask
                if (grow == seed).all():
                    break
                seed = grow
            labels[seed] = n
            rest &= ~seed
        return labels, n


def border_connected(cand: np.ndarray) -> np.ndarray:
    labels, n = label_regions(cand)
    if n == 0:
        return np.zeros_like(cand)
    edge = np.unique(np.concatenate([labels[0, :], labels[-1, :], labels[:, 0], labels[:, -1]]))
    edge = edge[edge > 0]
    return np.isin(labels, edge)


# ── 背景 key 偵測 ──────────────────────────────────────────
def detect_key(arr: np.ndarray):
    """由邊框取背景色。回傳 (rgb 或 None, share)。None = 已是透明底（邊框多數透明）。"""
    h, w = arr.shape[:2]
    ring = np.concatenate([arr[0, :], arr[-1, :], arr[1:-1, 0], arr[1:-1, w - 1]])
    if (ring[:, 3] < 16).mean() > 0.6:
        return None, 1.0
    rgb = ring[ring[:, 3] >= 16][:, :3].astype(np.int32)
    bins = (rgb >> 4)
    keys = bins[:, 0] * 256 + bins[:, 1] * 16 + bins[:, 2]
    vals, counts = np.unique(keys, return_counts=True)
    top = vals[counts.argmax()]
    sel = rgb[keys == top]
    return tuple(int(v) for v in sel.mean(axis=0).round()), float(counts.max() / len(ring))


def is_chroma(key) -> bool:
    return (max(key) - min(key)) >= 150


def choose_key(arr: np.ndarray) -> tuple[str, dict]:
    """替 AI 產圖挑離主體顏色最遠的 key。回傳 (名稱, 各候選分數)。分數 = 主體像素到 key 的第 2 百分位距離。"""
    sub = arr[arr[..., 3] > 128][:, :3].astype(np.float32)
    if len(sub) == 0:
        return "green", {}
    if len(sub) > 60000:
        sub = sub[:: len(sub) // 60000]
    scores = {n: float(np.percentile(np.linalg.norm(sub - np.array(c, dtype=np.float32), axis=1), 2)) for n, c in CHROMA_CANDIDATES.items()}
    best = max(("green", "magenta", "blue", "cyan"), key=lambda n: scores[n])
    return best, {k: round(v, 1) for k, v in scores.items()}


# ── 去背 ───────────────────────────────────────────────────
def cutout(arr: np.ndarray, key=None, t_hard=None, t_soft=None, reach: int = 3, holes: bool = True, min_hole: int = 12):
    """背景色 → 真 alpha。回傳 (rgba, stats)。

    1. 硬切：與 key 距離 ≤ t_hard 且經 key 色系連到邊框者，alpha=0
    2. 軟邊：硬切區 `reach` px 內、距離介於 t_hard～t_soft 者，解混色（observed = a·subject + (1-a)·key）得部分 alpha
    3. 內洞：被主體包住的 key 色口袋（手臂與身體間）一併清掉（--keep-holes 關閉）
    4. despill：邊緣帶上被 key 染到的通道壓回
    主體內部離邊緣遠的近 key 色材質不動。
    """
    stats = {"mode": "cutout"}
    if key is None:
        key, share = detect_key(arr)
        stats["key_share"] = round(share, 3)
        if key is None:
            stats.update(mode="already-transparent", key=None)
            return arr.copy(), stats
        if share < 0.5:
            raise ValueError(f"邊框不是單一背景色（最多的顏色只佔 {share:.0%}）；請用 --key 指定，或先把素材放在純色底上")
    chroma = is_chroma(key)
    t_hard = t_hard if t_hard is not None else (70 if chroma else 26)
    t_soft = t_soft if t_soft is not None else (150 if chroma else 64)
    rgb = arr[..., :3].astype(np.float32)
    k = np.array(key, dtype=np.float32)
    d = np.linalg.norm(rgb - k, axis=2)
    src_a = arr[..., 3].astype(np.float32) / 255.0

    cand = (d <= t_soft) | (src_a < 0.06)
    conn = border_connected(cand)
    hard = conn & ((d <= t_hard) | (src_a < 0.06))
    if holes and chroma:  # 白底／灰底不清內洞：主體本身常有白色高光，會被當成背景口袋挖掉
        labels, n = label_regions((d <= t_hard) & ~conn)
        if n:
            sizes = np.bincount(labels.ravel())
            keep = np.where(sizes >= min_hole)[0]
            pocket = np.isin(labels, keep[keep > 0])
            hard |= pocket
            stats["holes_px"] = int(pocket.sum())
    near = dilate(hard, reach)
    soft = near & ~hard & (d < t_soft)

    a = np.ones_like(d)
    a[hard] = 0.0
    a_soft = np.clip((d - t_hard) / max(1.0, (t_soft - t_hard)), 0.0, 1.0)
    a[soft] = a_soft[soft]
    out_rgb = rgb.copy()
    aa = np.maximum(a[soft], 0.08)[:, None]
    out_rgb[soft] = np.clip((rgb[soft] - (1.0 - aa) * k) / aa, 0, 255)

    if chroma:  # despill：只動邊緣帶
        band = dilate(hard, reach + 2) & ~hard
        lit = [i for i in range(3) if key[i] >= 160]
        dark = [i for i in range(3) if key[i] <= 96]
        if lit and dark and band.any():
            px = out_rgb[band]
            limit = px[:, dark].max(axis=1)
            excess = np.clip(px[:, lit].min(axis=1) - limit, 0, None)
            for i in lit:
                px[:, i] -= excess
            out_rgb[band] = px
            stats["despill_px"] = int((excess > 2).sum())

    out = np.dstack([np.clip(out_rgb, 0, 255), np.clip(a * src_a, 0, 1) * 255.0]).round().astype(np.uint8)
    opaque = out[..., 3] > 0
    stats.update(key=to_hex(key), chroma=chroma, t_hard=t_hard, t_soft=t_soft, reach=reach,
                 removed_share=round(float(hard.mean()), 4), soft_px=int(soft.sum()), subject_share=round(float(opaque.mean()), 4))
    if stats["subject_share"] < 0.005:
        raise ValueError("去背後幾乎沒有主體（<0.5%）；key 可能與主體同色，改用 --key 指定或調小 --t-hard")
    return out, stats


def key_leak_share(arr: np.ndarray, key, thr: float = 70.0) -> float:
    """不透明像素中仍貼近 key 色的比例（去背殘留）。"""
    op = arr[..., 3] >= 128
    if not op.any() or key is None:
        return 0.0
    d = np.linalg.norm(arr[..., :3][op].astype(np.float32) - np.array(key, dtype=np.float32), axis=1)
    return float((d < thr).mean())


# ── 格子排版 ────────────────────────────────────────────────
def to_uniform_cells(frames: list[np.ndarray], pad: int = 2, align: str = "bottom"):
    """各格裁邊後放進同尺寸格子。align=bottom：腳底中線對齊（角色）；center：置中（道具／特效）。"""
    trimmed = []
    for f in frames:
        bb = alpha_bbox(f)
        if bb is None:
            trimmed.append(np.zeros((1, 1, 4), dtype=np.uint8))
        else:
            trimmed.append(f[bb[1]:bb[3], bb[0]:bb[2]])
    cw = max(t.shape[1] for t in trimmed) + pad * 2
    ch = max(t.shape[0] for t in trimmed) + pad * 2
    cw += cw % 2
    out = []
    for t in trimmed:
        cell = np.zeros((ch, cw, 4), dtype=np.uint8)
        x = (cw - t.shape[1]) // 2
        y = ch - pad - t.shape[0] if align == "bottom" else (ch - t.shape[0]) // 2
        cell[y:y + t.shape[0], x:x + t.shape[1]] = t
        out.append(cell)
    return out, (cw, ch)


@functools.lru_cache(maxsize=8)
def checker(w: int, h: int, s: int = 8, a=(205, 205, 205), b=(245, 245, 245)) -> Image.Image:
    """棋盤底（有快取，會重複回傳同一張）：呼叫端先 .convert()／.copy() 再改，不要就地修改。"""
    yy, xx = np.mgrid[0:h, 0:w]
    m = ((xx // s + yy // s) % 2).astype(bool)
    img = np.empty((h, w, 3), dtype=np.uint8)
    img[m] = a; img[~m] = b
    return Image.fromarray(img, "RGB")
