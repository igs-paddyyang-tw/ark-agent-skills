#!/usr/bin/env python3
"""圖檔軌（1.2）：使用者自有的角色連續圖（分鏡圖／sprite sheet）→ 像素動畫全套產物。Pillow＋numpy，不開瀏覽器。

exit code：0 通過、1 自我檢查未過或輸入不可用、2 環境缺件（Pillow／numpy）。

用法:
  python3 storyboard_to_pixel.py input.png --out out                 # 自動偵測格數
  python3 storyboard_to_pixel.py input.png --cols 4 --rows 2 --fps 8 --height 48 --colors 16 --out out
主要參數:
  --height N      邏輯像素高度（去背時是角色高度，預設 48；場景模式是整格高度，預設 96）
  --colors N      色盤顏色數（預設 16，場景模式 24，上限 48）；--palette "#000000,#ffffff,..." 改用指定色盤
  --matte auto|key|grabcut|none
                  auto：純色或透明背景用 key；有場景背景且裝了 opencv 用 grabcut；否則 none
                  key=去掉與邊緣相連的背景色  grabcut=以格子中央為前景做分割  none=不去背，保留整格（場景模式）
  --erase x,y,w,h 抹掉每格內固定位置的標記（例如左上角格號），數值是格寬高的比例，例 0,0,0.2,0.14
  --align feet|cell   feet=每格以腳底中心對齊（去背時預設）；cell=保留各格原位置（場景模式預設）
  --inset 0.03    每格四邊先內縮的比例（切掉格線）
  --order 1,2,3   自訂影格順序（1 起算），可重複或省略
  --bg "#0b0b10"  預覽頁與接觸表的背景色（輸出的 PNG / SVG 本身是透明底）
"""
import argparse, json, pathlib, sys, time
try:
    import numpy as np
    from PIL import Image, ImageDraw
except ImportError as e:  # 缺件 → exit 2（與 verify_pixel.py 一致）；--help 不需要，照樣印說明
    if not {"-h", "--help"} & set(sys.argv[1:]):
        print(f'缺少套件：{e.name}（pip install Pillow numpy）', file=sys.stderr); sys.exit(2)
sys.path.insert(0, str(pathlib.Path(__file__).parent))
import sheet_export as px

T0 = time.time()
ap = argparse.ArgumentParser()
ap.add_argument('image'); ap.add_argument('--out', default='out')
ap.add_argument('--cols', type=int); ap.add_argument('--rows', type=int)
ap.add_argument('--fps', type=int, default=8); ap.add_argument('--height', type=int)
ap.add_argument('--colors', type=int); ap.add_argument('--palette')
ap.add_argument('--matte', choices=['auto', 'key', 'grabcut', 'none'], default='auto'); ap.add_argument('--erase')
ap.add_argument('--align', choices=['feet', 'cell'])
ap.add_argument('--inset', type=float, default=0.03); ap.add_argument('--tol', type=int, default=36)
ap.add_argument('--order'); ap.add_argument('--name', default='loop'); ap.add_argument('--bg', default='#0b0b10')
a = ap.parse_args()
out = pathlib.Path(a.out); out.mkdir(parents=True, exist_ok=True)
warn = []

src = Image.open(a.image).convert('RGBA'); SW, SH = src.size
rgb = np.asarray(src)[..., :3].astype(np.int16); alpha_src = np.asarray(src)[..., 3]

# ---- 背景色：有透明底就用 alpha，否則取四邊最常見的顏色 ----
has_alpha = bool((alpha_src < 8).mean() > 0.05)
edge = np.concatenate([rgb[0], rgb[-1], rgb[:, 0], rgb[:, -1]])
bgc = np.median(edge, axis=0).astype(np.int16)
ink = (alpha_src >= 8) if has_alpha else (np.abs(rgb - bgc).sum(-1) > a.tol)

# ---- 格數偵測：每條切線附近要有空白間隔，且每格都有內容；取通過者中格數最多的 ----
COLINK, ROWINK = ink.mean(0), ink.mean(1)
def grid_score(c, r):
    """每條切線附近（±6% 格寬）要找得到一條幾乎空白的直線；切過角色身體的切法找不到"""
    cw, ch = SW / c, SH / r; band = []
    for i in range(1, c): band.append(COLINK[max(0, int(i * cw - cw * .06)):int(i * cw + cw * .06) + 1].min())
    for j in range(1, r): band.append(ROWINK[max(0, int(j * ch - ch * .06)):int(j * ch + ch * .06) + 1].min())
    cells = [ink[int(j * ch + ch * .15):int((j + 1) * ch - ch * .15), int(i * cw + cw * .15):int((i + 1) * cw - cw * .15)].mean()
             for j in range(r) for i in range(c)]
    return (max(band) if band else 0.0), min(cells), float(np.median(cells))

if a.cols and a.rows: cols, rows, auto = a.cols, a.rows, False
else:
    cand = []
    for c in range(1, 13):
        for r in range(1, 7):
            if a.cols and c != a.cols or a.rows and r != a.rows: continue
            cut, fill, mid = grid_score(c, r); asp = (SW / c) / (SH / r)
            if cut < 0.08 * mid and fill > 0.25 * mid and 0.4 <= asp <= 2.5: cand.append((c * r, c, r))
    def seps(axis):
        """有場景背景的分鏡圖：找「整條幾乎同色」的分隔線，數出格數"""
        line_med = np.median(rgb, axis=axis, keepdims=True)
        uni = (np.abs(rgb - line_med).sum(-1) < 24).mean(axis) > 0.95
        L = len(uni); idx = np.nonzero(uni[int(L * .04):int(L * .96)])[0] + int(L * .04)
        groups = [g for g in np.split(idx, np.nonzero(np.diff(idx) > 2)[0] + 1) if 0 < len(g) <= max(3, L * .02)]   # 分隔線很細；大片同色區域不算
        centers = [float(g.mean()) for g in groups]; best = 1
        for n in range(2, 13):                                        # 每個等分位置都要有一條分隔線
            if all(any(abs(c - k * L / n) < L * .015 for c in centers) for k in range(1, n)): best = n
        return best
    c2, r2 = a.cols or seps(0), a.rows or seps(1)
    cand.append((c2 * r2, c2, r2))                                    # 兩種偵測法取格數較多者
    if max(cand, default=(1,))[0] < 2: print('偵測不到格數，請用 --cols / --rows 指定', file=sys.stderr); sys.exit(1)
    _, cols, rows = max(cand); auto = True

# ---- 去背方式 ----
def cell_box(i, j):
    cw, ch = SW / cols, SH / rows
    return int(i * cw + cw * a.inset), int(j * ch + ch * a.inset), int((i + 1) * cw - cw * a.inset), int((j + 1) * ch - ch * a.inset)
def ring_uniform(i, j):
    x0, y0, x1, y1 = cell_box(i, j); c = ink[y0:y1, x0:x1]; b = max(2, int(min(c.shape) * .04))
    ring = np.concatenate([c[:b].ravel(), c[-b:].ravel(), c[:, :b].ravel(), c[:, -b:].ravel()])
    return 1 - ring.mean()
matte = a.matte
if matte == 'auto':
    if has_alpha or np.mean([ring_uniform(i, j) for j in range(rows) for i in range(cols)]) > 0.7: matte = 'key'
    else:
        try: import cv2; matte = 'grabcut'
        except ImportError: matte = 'none'; warn.append('背景不是純色且沒有安裝 opencv，改為保留整格畫面（場景模式）')
SCENE = matte == 'none'
HEIGHT = a.height or (96 if SCENE else 48); COLORS = a.colors or (24 if SCENE else 16); ALIGN = a.align or ('cell' if SCENE else 'feet')
ERASE = [float(v) for v in a.erase.split(',')] if a.erase else None

# ---- 逐格：內縮 → 去背 → 留下主體 ----
def cut_cell(i, j):
    x0, y0, x1, y1 = cell_box(i, j)
    c_rgb = rgb[y0:y1, x0:x1].copy(); c_ink = ink[y0:y1, x0:x1]; ch_, cw_ = c_rgb.shape[:2]
    if ERASE:                                                       # 抹掉格內固定位置的標記（例如格號）
        ex, ey, ew, eh = ERASE; ex0, ey0, ex1, ey1 = int(ex * cw_), int(ey * ch_), int((ex + ew) * cw_), int((ey + eh) * ch_)
        try:
            import cv2
            msk = np.zeros((ch_, cw_), np.uint8); msk[ey0:ey1, ex0:ex1] = 255
            c_rgb = cv2.inpaint(c_rgb.astype(np.uint8), msk, 5, cv2.INPAINT_TELEA).astype(np.int16)
        except ImportError:
            c_rgb[ey0:ey1, ex0:ex1] = np.median(c_rgb[ey1:ey1 + 4, ex0:ex1].reshape(-1, 3), axis=0)
    if SCENE:
        return {'rgb': c_rgb, 'fg': np.ones((ch_, cw_), bool), 'bbox': (0, 0, cw_, ch_)}
    if matte == 'grabcut':                                          # 有場景背景：以格子中央為前景做分割
        import cv2
        k = max(1, -(-max(ch_, cw_) // 220)); smallc = np.ascontiguousarray(c_rgb[::k, ::k, ::-1].astype(np.uint8)); h_, w_ = smallc.shape[:2]
        gm = np.zeros((h_, w_), np.uint8); bgd = np.zeros((1, 65)); fgd = np.zeros((1, 65)); cv2.setRNGSeed(1)
        cv2.grabCut(smallc, gm, (int(w_ * .08), int(h_ * .06), int(w_ * .84), int(h_ * .9)), bgd, fgd, 4, cv2.GC_INIT_WITH_RECT)
        gm = cv2.medianBlur(((gm == 1) | (gm == 3)).astype(np.uint8) * 255, 5) > 127          # 撫平鋸齒狀的分割邊緣
        fg = np.repeat(np.repeat(gm, k, 0), k, 1)[:ch_, :cw_]
        if fg.shape != (ch_, cw_): fg = np.pad(fg, ((0, ch_ - fg.shape[0]), (0, cw_ - fg.shape[1])))
        fg = fg.copy()
    else:                                                           # 純色或透明背景：只去掉與邊緣相連的背景
        arr = np.pad((~c_ink).astype(np.uint8) * 255, 1, constant_values=255)
        m = Image.frombytes('L', arr.shape[::-1], arr.tobytes())
        ImageDraw.floodfill(m, (0, 0), 128)
        fg = np.asarray(m)[1:-1, 1:-1] != 128
    # 主體篩選：低解析連通區，丟掉遠小於主體的雜物（格號、文字）
    k = max(1, min(fg.shape) // 96); small = fg[::k, ::k]; lab = np.zeros(small.shape, np.int32); sizes = [0]
    for sy, sx in zip(*np.nonzero(small)):
        if lab[sy, sx]: continue
        n = len(sizes); stack = [(sy, sx)]; lab[sy, sx] = n; cnt_ = 0
        while stack:
            yy, xx = stack.pop(); cnt_ += 1
            for dy in (-1, 0, 1):
                for dx in (-1, 0, 1):
                    ny, nx = yy + dy, xx + dx
                    if 0 <= ny < small.shape[0] and 0 <= nx < small.shape[1] and small[ny, nx] and not lab[ny, nx]:
                        lab[ny, nx] = n; stack.append((ny, nx))
        sizes.append(cnt_)
    if len(sizes) == 1: return None
    keep = np.array([s >= max(sizes) * 0.2 for s in sizes]); keep[0] = False
    km = np.repeat(np.repeat(keep[lab], k, 0), k, 1)[:fg.shape[0], :fg.shape[1]]
    if km.shape != fg.shape: km = np.pad(km, ((0, fg.shape[0] - km.shape[0]), (0, fg.shape[1] - km.shape[1])))
    fg &= km
    ys, xs = np.nonzero(fg)
    return {'rgb': c_rgb, 'fg': fg, 'bbox': (xs.min(), ys.min(), xs.max() + 1, ys.max() + 1)}

cells = [cut_cell(i, j) for j in range(rows) for i in range(cols)]
empty = [n + 1 for n, c in enumerate(cells) if c is None]
if empty: warn.append(f'第 {empty} 格是空的，已略過')
cells = [c for c in cells if c is not None]
if a.order: cells = [cells[int(k) - 1] for k in a.order.split(',')]
if len(cells) < 2: print('有效影格少於 2 格', file=sys.stderr); sys.exit(1)

# ---- 統一縮放比例（以最高的主體為準）與畫布 ----
hmax = max(c['bbox'][3] - c['bbox'][1] for c in cells); s = HEIGHT / hmax
if hmax < HEIGHT * 2: warn.append(f'來源主體只有 {hmax}px 高，縮到 {HEIGHT}px 的像素化效果有限')
def shrink(c):
    """以預乘 alpha 做面積平均縮小，再把 alpha 二值化 → 邊緣不留半透明"""
    if ALIGN == 'feet': x0, y0, x1, y1 = c['bbox']
    else: x0, y0, x1, y1 = UB
    f = c['fg'][y0:y1, x0:x1].astype(np.float32); col = c['rgb'][y0:y1, x0:x1].astype(np.float32) * f[..., None]
    w, h = max(1, round((x1 - x0) * s)), max(1, round((y1 - y0) * s))
    A = np.asarray(Image.fromarray(f).resize((w, h), Image.BOX))
    C = np.stack([np.asarray(Image.fromarray(col[..., k]).resize((w, h), Image.BOX)) for k in range(3)], -1)
    return np.clip(C / np.maximum(A, 1e-6)[..., None], 0, 255).astype(np.uint8), A >= 0.5
UB = (min(c['bbox'][0] for c in cells), min(c['bbox'][1] for c in cells), max(c['bbox'][2] for c in cells), max(c['bbox'][3] for c in cells))
small = [shrink(c) for c in cells]
PADC = 0 if SCENE else 1
W = max(m.shape[1] for _, m in small) + 2 * PADC; H = max(m.shape[0] for _, m in small) + 2 * PADC
W += 0 if SCENE else W % 2
canvas = []
for col, m in small:
    h, w = m.shape; ox = (W - w) // 2; oy = H - PADC - h if ALIGN == 'feet' else PADC
    C = np.zeros((H, W, 3), np.uint8); M = np.zeros((H, W), bool); C[oy:oy + h, ox:ox + w] = col; M[oy:oy + h, ox:ox + w] = m
    canvas.append((C, M))

# ---- 全部影格共用一個色盤（不抖色）----
allpix = np.concatenate([C[M] for C, M in canvas])
if a.palette:
    pal = [p.strip() for p in a.palette.split(',')]
else:
    # 像素畫色盤：先把顏色分箱，再用「離已選顏色最遠 × 出現次數」逐一挑色。
    # 這樣小面積但醒目的顏色（眼睛、鼻子）不會被大面積的相近色擠掉；太接近的顏色不重複挑。
    n = min(COLORS, 48); WGT = np.array([3, 4, 2], np.float64)
    key = (allpix.astype(np.int32) >> 4); key = key[:, 0] * 256 + key[:, 1] * 16 + key[:, 2]
    uk, inv, cnt = np.unique(key, return_inverse=True, return_counts=True)
    mean = np.stack([np.bincount(inv, allpix[:, k].astype(np.float64)) for k in range(3)], 1) / cnt[:, None]
    ok = cnt >= 3; mean, cnt = mean[ok], cnt[ok]
    sel = [int(cnt.argmax())]; dmin = (((mean - mean[sel[0]]) ** 2) * WGT).sum(1)
    while len(sel) < min(n, len(mean)):
        score = np.sqrt(dmin) * cnt ** 0.25; k = int(score.argmax())
        if dmin[k] < 16 ** 2: break                                  # 剩下的都太接近已選顏色
        sel.append(k); dmin = np.minimum(dmin, (((mean - mean[k]) ** 2) * WGT).sum(1))
    cen = mean[sel]
    for _ in range(2):                                               # 兩輪重新取平均，讓色盤貼近實際像素
        lab = ((((mean[:, None] - cen[None]) ** 2) * WGT).sum(-1)).argmin(1)
        for j in range(len(cen)):
            m_ = lab == j
            if m_.any(): cen[j] = (mean[m_] * cnt[m_, None]).sum(0) / cnt[m_].sum()
    pal = sorted({'#%02x%02x%02x' % tuple(int(round(v)) for v in c) for c in cen}, key=lambda h: sum(px.hex2rgb(h)))
P = np.array([px.hex2rgb(h) for h in pal], np.int32)
frames = []
for C, M in canvas:
    d = ((C[:, :, None, :].astype(np.int32) - P[None, None]) ** 2 * np.array([3, 4, 2])).sum(-1)   # 加權色差
    idx = d.argmin(-1).astype(np.int16); idx[~M] = -1
    # 清掉孤立像素（四鄰全透明）
    op = (idx >= 0) & (not SCENE); pad = np.pad(op, 1); iso = op & ~(pad[:-2, 1:-1] | pad[2:, 1:-1] | pad[1:-1, :-2] | pad[1:-1, 2:]); idx[iso] = -1
    frames.append(idx)

checks = px.export_all(frames, pal, a.fps, out, a.name, a.bg, sheet_cols=min(len(frames), 8))
if not 8 <= a.fps <= 12: warn.append(f'FPS={a.fps} 不在 8–12（verify_pixel.py 會標記）')
if max(checks['sheet_size']) > 4096: warn.append(f'spritesheet {checks["sheet_size"]} 超過 4096，手機 GPU 上整張會變黑 → 減格數或降 --height')
if checks['identical_neighbors']: warn.append(f'影格 {checks["identical_neighbors"]} 與下一格完全相同')
if checks['median_step_diff'] and checks['seam_diff'] > checks['median_step_diff'] * 2.5:
    warn.append(f'循環接縫差異 {checks["seam_diff"]} 明顯大於格間差異 {checks["median_step_diff"]}，最後一格可能接不回第一格')
drift = [round(float(((c['bbox'][0] + c['bbox'][2]) / 2 - (cells[0]['bbox'][0] + cells[0]['bbox'][2]) / 2) * s), 1) for c in cells]
report = {'ok': checks['svg_roundtrip_exact'] and checks['in_palette'], 'source': f'{SW}x{SH}', 'grid': f'{cols}x{rows}', 'grid_auto': auto,
          'frames': len(frames), 'canvas': f'{W}x{H}', 'fps': a.fps, 'duration': round(len(frames) / a.fps, 3), 'align': ALIGN, 'matte': matte,
          'palette': pal, 'x_drift_px': drift, 'checks': checks, 'warnings': warn, 'seconds': round(time.time() - T0, 2),
          'outputs': ['frames/', 'spritesheet.png', 'spritesheet.json', 'anim.svg', 'storyboard.svg', 'preview.html', '_contact_sheet.png']}
(out / 'report.json').write_text(json.dumps(report, ensure_ascii=False, indent=2))
print(json.dumps(report, ensure_ascii=False, indent=2))
sys.exit(0 if report['ok'] else 1)
