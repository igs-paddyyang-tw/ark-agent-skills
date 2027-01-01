#!/usr/bin/env node
// trace.mjs —— 圖檔軌（skill 1.3.0）：使用者自有的角色連續圖（分鏡圖／sprite sheet）→ 向量逐格動畫。
//
// 與產生器（svg_anim／gamekit）的分工：產生器不讀任何圖片；這支是唯一「讀圖描形」的入口，只給使用者自己擁有的圖用，
//   輸出的 meta.source 固定為 'trace'，不進物種登錄表、不算原創產生器的產物。
// 核心 traceStoryboard() 零相依、瀏覽器與 node 共用；同一張圖＋同參數 → 逐位元組相同。
//
// 函式庫：
//   import { traceStoryboard } from './trace.mjs';
//   const { frames, meta } = traceStoryboard({ w, h, data /* RGBA Uint8 */ }, { name: 'cat', fps: 8 });   // frames.loop：SVG 字串陣列
// CLI：
//   node trace.mjs --image in.png --out out/ [--name cat] [--cols 4 --rows 2] [--fps 8] [--detail 240] [--colors 24]
//                  [--matte auto|key|none] [--erase x,y,w,h] [--order 1,2,3] [--inset 0.03] [--tol 36] [--smooth 0.8] [--sheet [--scale 2]]
//   node trace.mjs --check out/ [--max-kb 128]
// 產物：<name>/loop_<i>.svg、anim.svg（預覽用，SMIL 逐格切換）、storyboard.svg、manifest.json、preview.html；--sheet 另出 <name>.png＋<name>.json
// exit：0 成功／1 驗證失敗／2 參數錯／3 需要 Chromium 但找不到（非 PNG 輸入、--sheet）
export const TRACE_VERSION = '0.1.0';

const hex = (c) => '#' + c.map((v) => Math.round(v).toString(16).padStart(2, '0')).join('');
const median = (a) => { const s = Float64Array.from(a).sort(); return s[s.length >> 1]; };
const f1 = (v) => String(Math.round(v * 10) / 10);

// ── 1. 格數偵測 ───────────────────────────────────────────────────────────────
/** 回傳 { cols, rows, bg:[r,g,b], hasAlpha }。兩種線索取格數較多者：① 純色底看切線附近的留白 ② 場景底看整條同色的分隔線 */
export function detectGrid(img, { tol = 36, cols, rows } = {}) {
  const { w, h, data } = img;
  let transparent = 0; for (let i = 3; i < data.length; i += 4 * 97) if (data[i] < 8) transparent++;
  const hasAlpha = transparent / (data.length / (4 * 97)) > 0.05;
  const edge = [[], [], []];
  for (let x = 0; x < w; x++) for (const y of [0, h - 1]) for (let k = 0; k < 3; k++) edge[k].push(data[(y * w + x) * 4 + k]);
  for (let y = 0; y < h; y++) for (const x of [0, w - 1]) for (let k = 0; k < 3; k++) edge[k].push(data[(y * w + x) * 4 + k]);
  const bg = edge.map(median);
  const ink = new Uint8Array(w * h);
  for (let i = 0; i < w * h; i++) ink[i] = hasAlpha ? (data[i * 4 + 3] >= 8 ? 1 : 0) : (Math.abs(data[i * 4] - bg[0]) + Math.abs(data[i * 4 + 1] - bg[1]) + Math.abs(data[i * 4 + 2] - bg[2]) > tol ? 1 : 0);
  if (cols && rows) return { cols, rows, bg, hasAlpha, ink, auto: false };
  const colInk = new Float64Array(w), rowInk = new Float64Array(h);
  for (let y = 0; y < h; y++) for (let x = 0; x < w; x++) if (ink[y * w + x]) { colInk[x] += 1 / h; rowInk[y] += 1 / w; }
  const minIn = (arr, lo, hi) => { let m = 1; for (let i = Math.max(0, lo); i <= Math.min(arr.length - 1, hi); i++) m = Math.min(m, arr[i]); return m; };
  const fill = (x0, y0, x1, y1) => { let n = 0, t = 0; for (let y = y0; y < y1; y += 2) for (let x = x0; x < x1; x += 2) { t++; n += ink[y * w + x]; } return t ? n / t : 0; };
  let best = [1, 1, 1];
  for (let c = 1; c <= 12; c++) for (let r = 1; r <= 6; r++) {
    if ((cols && c !== cols) || (rows && r !== rows)) continue;
    const cw = w / c, ch = h / r, asp = cw / ch; if (asp < 0.4 || asp > 2.5) continue;
    let cut = 0;
    for (let i = 1; i < c; i++) cut = Math.max(cut, minIn(colInk, Math.floor(i * cw - cw * 0.06), Math.floor(i * cw + cw * 0.06)));
    for (let j = 1; j < r; j++) cut = Math.max(cut, minIn(rowInk, Math.floor(j * ch - ch * 0.06), Math.floor(j * ch + ch * 0.06)));
    const fills = []; for (let j = 0; j < r; j++) for (let i = 0; i < c; i++) fills.push(fill(Math.floor(i * cw + cw * 0.15), Math.floor(j * ch + ch * 0.15), Math.floor((i + 1) * cw - cw * 0.15), Math.floor((j + 1) * ch - ch * 0.15)));
    const mid = median(fills);
    if (cut < 0.08 * mid && Math.min(...fills) > 0.25 * mid && c * r > best[0]) best = [c * r, c, r];
  }
  const seps = (horizontal) => {              // 整條幾乎同色的細線＝分隔線；每個等分位置都要有一條
    const L = horizontal ? h : w, M = horizontal ? w : h, uni = [];
    for (let a = Math.floor(L * 0.04); a < L * 0.96; a++) {
      const ch = [[], [], []];
      for (let b = 0; b < M; b += 3) { const i = (horizontal ? a * w + b : b * w + a) * 4; for (let k = 0; k < 3; k++) ch[k].push(data[i + k]); }
      const med = ch.map(median); let ok = 0;
      for (let t = 0; t < ch[0].length; t++) if (Math.abs(ch[0][t] - med[0]) + Math.abs(ch[1][t] - med[1]) + Math.abs(ch[2][t] - med[2]) < 24) ok++;
      if (ok / ch[0].length > 0.95) uni.push(a);
    }
    const groups = []; for (const a of uni) { const g = groups[groups.length - 1]; if (g && a - g[g.length - 1] <= 2) g.push(a); else groups.push([a]); }
    const centers = groups.filter((g) => g.length <= Math.max(3, L * 0.02)).map((g) => (g[0] + g[g.length - 1]) / 2);
    let n = 1; for (let k = 2; k <= 12; k++) { let all = true; for (let i = 1; i < k; i++) if (!centers.some((c) => Math.abs(c - i * L / k) < L * 0.015)) { all = false; break; } if (all) n = k; }
    return n;
  };
  const c2 = cols ?? seps(false), r2 = rows ?? seps(true);
  if (c2 * r2 > best[0]) best = [c2 * r2, c2, r2];
  return { cols: best[1], rows: best[2], bg, hasAlpha, ink, auto: true };
}

// ── 2. 色盤：先分箱，再挑「離已選顏色最遠 × 出現次數」；小面積的醒目色（眼睛、鼻子）不會被擠掉 ──
export function pickPalette(pixels /* [r,g,b]… 的 Float 陣列，長度 3n */, k) {
  const W3 = [3, 4, 2], bins = new Map(), n = pixels.length / 3;
  for (let i = 0; i < n; i++) {
    const r = pixels[i * 3], g = pixels[i * 3 + 1], b = pixels[i * 3 + 2], key = ((r >> 4) << 8) | ((g >> 4) << 4) | (b >> 4);
    let e = bins.get(key); if (!e) bins.set(key, e = [0, 0, 0, 0]); e[0] += r; e[1] += g; e[2] += b; e[3]++;
  }
  const B = [...bins.entries()].sort((a, b) => a[0] - b[0]).map(([, e]) => ({ c: [e[0] / e[3], e[1] / e[3], e[2] / e[3]], n: e[3] })).filter((e) => e.n >= 3);
  if (!B.length) throw new Error('圖裡沒有可用的像素');
  const d2 = (a, b) => W3[0] * (a[0] - b[0]) ** 2 + W3[1] * (a[1] - b[1]) ** 2 + W3[2] * (a[2] - b[2]) ** 2;
  let first = 0; B.forEach((e, i) => { if (e.n > B[first].n) first = i; });
  const cen = [B[first].c.slice()], dmin = B.map((e) => d2(e.c, cen[0]));
  while (cen.length < Math.min(k, B.length)) {
    let bi = -1, bs = -1; B.forEach((e, i) => { const s = Math.sqrt(dmin[i]) * e.n ** 0.25; if (s > bs) { bs = s; bi = i; } });
    if (dmin[bi] < 16 ** 2) break;
    cen.push(B[bi].c.slice()); B.forEach((e, i) => { dmin[i] = Math.min(dmin[i], d2(e.c, B[bi].c)); });
  }
  for (let it = 0; it < 2; it++) {
    const acc = cen.map(() => [0, 0, 0, 0]);
    for (const e of B) { let b = 0, bd = Infinity; cen.forEach((c, j) => { const d = d2(e.c, c); if (d < bd) { bd = d; b = j; } }); for (let t = 0; t < 3; t++) acc[b][t] += e.c[t] * e.n; acc[b][3] += e.n; }
    acc.forEach((a, j) => { if (a[3]) cen[j] = [a[0] / a[3], a[1] / a[3], a[2] / a[3]]; });
  }
  return [...new Set(cen.map(hex))].sort();
}

// ── 3. 描邊：二值遮罩 → 封閉輪廓 → 化簡 → 平滑路徑 ──────────────────────────────
/** mask（Uint8，w×h）→ 封閉迴圈陣列（格點座標，外框順時針、洞逆時針） */
export function contours(mask, w, h) {
  const W1 = w + 1, out = new Map();                       // 起點 → [終點…]
  const add = (a, b) => { const l = out.get(a); if (l) l.push(b); else out.set(a, [b]); };
  const at = (x, y) => x >= 0 && y >= 0 && x < w && y < h && mask[y * w + x];
  for (let y = 0; y < h; y++) for (let x = 0; x < w; x++) if (mask[y * w + x]) {
    const a = y * W1 + x, b = a + 1, c = a + W1 + 1, d = a + W1;
    if (!at(x, y - 1)) add(a, b); if (!at(x + 1, y)) add(b, c); if (!at(x, y + 1)) add(c, d); if (!at(x - 1, y)) add(d, a);
  }
  const loops = [];
  for (const start of [...out.keys()].sort((p, q) => p - q)) {
    while (out.get(start)?.length) {
      const loop = []; let cur = start, px = 0, py = 0;
      for (;;) {
        const l = out.get(cur); if (!l || !l.length) break;
        let pick = 0;
        if (l.length > 1) {                                 // 斜角相碰：優先右轉，讓兩塊各自成圈
          let bs = -9; l.forEach((nx, i) => { const dx = (nx % W1) - (cur % W1), dy = Math.floor(nx / W1) - Math.floor(cur / W1), s = px * dy - py * dx; if (s > bs) { bs = s; pick = i; } });
        }
        const nxt = l.splice(pick, 1)[0];
        loop.push([cur % W1, Math.floor(cur / W1)]);
        px = (nxt % W1) - (cur % W1); py = Math.floor(nxt / W1) - Math.floor(cur / W1); cur = nxt;
        if (cur === start) break;
      }
      if (loop.length >= 4) loops.push(loop);
    }
  }
  return loops;
}
const area = (p) => { let a = 0; for (let i = 0; i < p.length; i++) { const q = p[(i + 1) % p.length]; a += p[i][0] * q[1] - q[0] * p[i][1]; } return a / 2; };
function rdp(pts, eps) {                                    // 開放折線（含頭尾）
  if (pts.length < 3) return pts;
  const keep = new Uint8Array(pts.length); keep[0] = keep[pts.length - 1] = 1; const st = [[0, pts.length - 1]];
  while (st.length) {
    const [a, b] = st.pop(), ax = pts[a][0], ay = pts[a][1], dx = pts[b][0] - ax, dy = pts[b][1] - ay, len = Math.hypot(dx, dy) || 1;
    let mi = -1, md = eps;
    for (let i = a + 1; i < b; i++) { const d = Math.abs((pts[i][0] - ax) * dy - (pts[i][1] - ay) * dx) / len; if (d > md) { md = d; mi = i; } }
    if (mi >= 0) { keep[mi] = 1; st.push([a, mi], [mi, b]); }
  }
  return pts.filter((_, i) => keep[i]);
}
/** 封閉迴圈 → path d。貼著畫布邊的點與尖角保留成直線轉折，其餘用二次曲線通過各邊中點 */
export function loopPath(loop, w, h, eps) {
  let far = 0, fd = -1; loop.forEach((p, i) => { const d = (p[0] - loop[0][0]) ** 2 + (p[1] - loop[0][1]) ** 2; if (d > fd) { fd = d; far = i; } });
  const a = rdp(loop.slice(0, far + 1), eps), b = rdp([...loop.slice(far), loop[0]], eps);
  const P = [...a.slice(0, -1), ...b.slice(0, -1)], n = P.length;
  if (n < 3) return '';
  const onEdge = (p) => p[0] <= 0 || p[1] <= 0 || p[0] >= w || p[1] >= h;
  const sharp = P.map((p, i) => {
    const q = P[(i + n - 1) % n], r = P[(i + 1) % n], ux = p[0] - q[0], uy = p[1] - q[1], vx = r[0] - p[0], vy = r[1] - p[1];
    return onEdge(p) || (ux * vx + uy * vy) / ((Math.hypot(ux, uy) || 1) * (Math.hypot(vx, vy) || 1)) < 0.2;
  });
  const mid = (i) => { const p = P[i], q = P[(i + 1) % n]; return [(p[0] + q[0]) / 2, (p[1] + q[1]) / 2]; };
  let s0 = sharp.indexOf(true), d;
  if (s0 < 0) { const m = mid(n - 1); d = `M${f1(m[0])} ${f1(m[1])}`; for (let i = 0; i < n; i++) { const m2 = mid(i); d += `Q${f1(P[i][0])} ${f1(P[i][1])} ${f1(m2[0])} ${f1(m2[1])}`; } return d + 'Z'; }
  d = `M${f1(P[s0][0])} ${f1(P[s0][1])}`;
  for (let t = 1; t <= n; t++) {
    const i = (s0 + t) % n, prev = (i + n - 1) % n;
    if (sharp[i]) { d += `L${f1(P[i][0])} ${f1(P[i][1])}`; continue; }
    if (sharp[prev]) { const m = mid(prev); d += `L${f1(m[0])} ${f1(m[1])}`; }
    const m2 = mid(i); d += `Q${f1(P[i][0])} ${f1(P[i][1])} ${f1(m2[0])} ${f1(m2[1])}`;
  }
  return d + 'Z';
}

// ── 4. 主流程 ─────────────────────────────────────────────────────────────────
/**
 * @param img { w, h, data: Uint8Array|Uint8ClampedArray（RGBA） }
 * @returns { frames: { loop: string[] }, meta }
 */
export function traceStoryboard(img, opt = {}) {
  const o = { name: 'trace', fps: 8, detail: 240, matte: 'auto', inset: 0.03, tol: 36, smooth: 0.8, minArea: 6, ...opt };
  if (!/^[A-Za-z0-9_-]+$/.test(o.name)) throw new Error('name 只能用英數、底線、連字號');
  const { w, h, data } = img, warnings = [];
  const g = detectGrid(img, o), { cols, rows, bg, hasAlpha } = g;
  if (cols * rows < 2) throw new Error('偵測不到格數，請用 cols／rows 指定');
  const cw = w / cols, ch = h / rows;
  const box = (i, j) => [Math.floor(i * cw + cw * o.inset), Math.floor(j * ch + ch * o.inset), Math.floor((i + 1) * cw - cw * o.inset), Math.floor((j + 1) * ch - ch * o.inset)];
  // 去背方式：格子外圈大多是背景色 → key，否則保留整格（場景）
  let matte = o.matte;
  if (matte === 'auto') {
    let u = 0;
    for (let j = 0; j < rows; j++) for (let i = 0; i < cols; i++) {
      const [x0, y0, x1, y1] = box(i, j), b = Math.max(2, Math.floor(Math.min(x1 - x0, y1 - y0) * 0.04)); let n = 0, t = 0;
      for (let y = y0; y < y1; y++) for (let x = x0; x < x1; x++) if (x < x0 + b || x >= x1 - b || y < y0 + b || y >= y1 - b) { t++; n += g.ink[y * w + x]; }
      u += 1 - n / t;
    }
    matte = hasAlpha || u / (cols * rows) > 0.7 ? 'key' : 'none';
  }
  if (matte !== 'key' && matte !== 'none') throw new Error('matte 只支援 auto／key／none');
  const scene = matte === 'none', K = Math.min(o.colors ?? (scene ? 32 : 16), 64);
  // 逐格：抹標記 → 面積平均縮到工作解析度
  const [bx0, by0, bx1, by1] = box(0, 0), sc = Math.min(1, o.detail / Math.max(bx1 - bx0, by1 - by0));
  const wk = Math.max(2, Math.round((bx1 - bx0) * sc)), hk = Math.max(2, Math.round((by1 - by0) * sc));
  const er = o.erase ? String(o.erase).split(',').map(Number) : null;
  let cells = [];
  for (let j = 0; j < rows; j++) for (let i = 0; i < cols; i++) {
    const [x0, y0] = box(i, j), sw = bx1 - bx0, sh = by1 - by0;
    const src = (x, y) => {                                 // 取樣（抹除區以下方鏡射填補）
      if (er) { const ex0 = er[0] * sw, ey0 = er[1] * sh, ex1 = ex0 + er[2] * sw, ey1 = ey0 + er[3] * sh; if (x >= ex0 && x < ex1 && y >= ey0 && y < ey1) y = Math.min(sh - 1, Math.floor(2 * ey1 - y)); }
      return ((y0 + y) * w + x0 + x) * 4;
    };
    const rgb = new Float32Array(wk * hk * 3), cov = new Float32Array(wk * hk);
    for (let y = 0; y < hk; y++) for (let x = 0; x < wk; x++) {
      const xa = Math.floor(x / sc), xb = Math.max(xa + 1, Math.min(sw, Math.floor((x + 1) / sc))), ya = Math.floor(y / sc), yb = Math.max(ya + 1, Math.min(sh, Math.floor((y + 1) / sc)));
      let r = 0, gg = 0, b = 0, a = 0, t = 0;
      for (let yy = ya; yy < yb; yy++) for (let xx = xa; xx < xb; xx++) { const p = src(Math.min(sw - 1, xx), Math.min(sh - 1, yy)), al = hasAlpha ? data[p + 3] / 255 : 1; r += data[p] * al; gg += data[p + 1] * al; b += data[p + 2] * al; a += al; t++; }
      const q = (y * wk + x) * 3; if (a > 0) { rgb[q] = r / a; rgb[q + 1] = gg / a; rgb[q + 2] = b / a; } cov[y * wk + x] = a / t;
    }
    const fg = new Uint8Array(wk * hk);
    if (scene) fg.fill(1);
    else {
      const isBg = (p) => cov[p] < 0.5 || (!hasAlpha && Math.abs(rgb[p * 3] - bg[0]) + Math.abs(rgb[p * 3 + 1] - bg[1]) + Math.abs(rgb[p * 3 + 2] - bg[2]) <= o.tol);
      const seen = new Uint8Array(wk * hk), st = [];           // 只去掉與邊緣相連的背景（角色內部的白色保留）
      for (let x = 0; x < wk; x++) st.push(x, (hk - 1) * wk + x); for (let y = 0; y < hk; y++) st.push(y * wk, y * wk + wk - 1);
      while (st.length) { const p = st.pop(); if (seen[p] || !isBg(p)) continue; seen[p] = 1; const x = p % wk; if (x > 0) st.push(p - 1); if (x < wk - 1) st.push(p + 1); if (p >= wk) st.push(p - wk); if (p < wk * (hk - 1)) st.push(p + wk); }
      for (let p = 0; p < wk * hk; p++) fg[p] = seen[p] ? 0 : 1;
      // 丟掉遠小於主體的雜物（格號、文字）
      const lab = new Int32Array(wk * hk), sizes = [0];
      for (let p0 = 0; p0 < wk * hk; p0++) if (fg[p0] && !lab[p0]) {
        const id = sizes.length; let n = 0; const q = [p0]; lab[p0] = id;
        while (q.length) { const p = q.pop(); n++; const x = p % wk, y = (p - x) / wk; for (let dy = -1; dy <= 1; dy++) for (let dx = -1; dx <= 1; dx++) { const nx = x + dx, ny = y + dy; if (nx >= 0 && ny >= 0 && nx < wk && ny < hk) { const np = ny * wk + nx; if (fg[np] && !lab[np]) { lab[np] = id; q.push(np); } } } }
        sizes.push(n);
      }
      const big = Math.max(...sizes); for (let p = 0; p < wk * hk; p++) if (fg[p] && sizes[lab[p]] < big * 0.2) fg[p] = 0;
    }
    let minX = wk, minY = hk, maxX = -1, maxY = -1;
    for (let p = 0; p < wk * hk; p++) if (fg[p]) { const x = p % wk, y = (p - x) / wk; if (x < minX) minX = x; if (x > maxX) maxX = x; if (y < minY) minY = y; if (y > maxY) maxY = y; }
    cells.push(maxX < 0 ? null : { rgb, fg, bbox: [minX, minY, maxX + 1, maxY + 1] });
  }
  const empty = cells.map((c, i) => (c ? 0 : i + 1)).filter(Boolean); if (empty.length) warnings.push(`第 ${empty.join('、')} 格是空的，已略過`);
  cells = cells.filter(Boolean);
  if (o.order) cells = String(o.order).split(',').map((k) => { const c = cells[Number(k) - 1]; if (!c) throw new Error(`order 的 ${k} 超出範圍`); return c; });
  if (cells.length < 2) throw new Error('有效影格少於 2 格');
  // 畫布：場景＝整格；去背＝各格以腳底中心對齊
  const pad = scene ? 0 : 2, W = scene ? wk : Math.max(...cells.map((c) => c.bbox[2] - c.bbox[0])) + pad * 2, H = scene ? hk : Math.max(...cells.map((c) => c.bbox[3] - c.bbox[1])) + pad * 2;
  const all = []; for (const c of cells) for (let p = 0; p < wk * hk; p++) if (c.fg[p]) all.push(c.rgb[p * 3], c.rgb[p * 3 + 1], c.rgb[p * 3 + 2]);
  const palette = o.palette ? String(o.palette).split(',').map((s) => s.trim().toLowerCase()) : pickPalette(all, K);
  const PR = palette.map((s) => [1, 3, 5].map((i) => parseInt(s.slice(i, i + 2), 16)));
  const counts = new Float64Array(palette.length), labels = [];
  for (const c of cells) {
    const L = new Int16Array(W * H).fill(-1), ox = scene ? 0 : Math.floor((W - (c.bbox[2] - c.bbox[0])) / 2) - c.bbox[0], oy = scene ? 0 : H - pad - c.bbox[3];
    for (let y = c.bbox[1]; y < c.bbox[3]; y++) for (let x = c.bbox[0]; x < c.bbox[2]; x++) {
      const p = y * wk + x; if (!c.fg[p]) continue;
      let b = 0, bd = Infinity; for (let k = 0; k < PR.length; k++) { const d = 3 * (c.rgb[p * 3] - PR[k][0]) ** 2 + 4 * (c.rgb[p * 3 + 1] - PR[k][1]) ** 2 + 2 * (c.rgb[p * 3 + 2] - PR[k][2]) ** 2; if (d < bd) { bd = d; b = k; } }
      L[(y + oy) * W + x + ox] = b;
    }
    // 3×3 多數決一次：抹掉毛邊雜點
    { const S = L.slice(), cnt = new Map();
      for (let y = 1; y < H - 1; y++) for (let x = 1; x < W - 1; x++) { const p = y * W + x; if (S[p] < 0) continue; cnt.clear(); let bc = S[p], bn = 0;
        for (let dy = -1; dy <= 1; dy++) for (let dx = -1; dx <= 1; dx++) { const v = S[p + dy * W + dx]; if (v < 0) continue; const n = (cnt.get(v) ?? 0) + 1; cnt.set(v, n); if (n > bn || (n === bn && v === S[p])) { bn = n; bc = v; } }
        if (bn >= 5) L[p] = bc; } }
    // 小碎塊併入鄰近的最大色（減少路徑數）
    const seen = new Uint8Array(W * H);
    for (let p0 = 0; p0 < W * H; p0++) if (L[p0] >= 0 && !seen[p0]) {
      const col = L[p0], comp = [p0], nb = new Map(); seen[p0] = 1;
      for (let qi = 0; qi < comp.length; qi++) { const p = comp[qi], x = p % W; for (const np of [x > 0 ? p - 1 : -1, x < W - 1 ? p + 1 : -1, p - W, p + W]) { if (np < 0 || np >= W * H) continue; if (L[np] === col) { if (!seen[np]) { seen[np] = 1; comp.push(np); } } else if (L[np] >= 0) nb.set(L[np], (nb.get(L[np]) ?? 0) + 1); } }
      if (comp.length < o.minArea && nb.size) { let bc = col, bn = -1; for (const [k, n] of [...nb.entries()].sort((a, b) => a[0] - b[0])) if (n > bn) { bn = n; bc = k; } for (const p of comp) L[p] = bc; }
    }
    for (let p = 0; p < W * H; p++) if (L[p] >= 0) counts[L[p]]++;
    labels.push(L);
  }
  // 疊層描邊：依面積由大到小畫。每一色只描自己的區域，但往「之後才畫的顏色」擴張 2 px 墊在下面 →
  // 相鄰色塊各自化簡後也不會露縫，且每條邊界只出現兩次（整疊聯集的作法會重複很多次，檔案大好幾倍）
  const order = palette.map((_, i) => i).sort((a, b) => counts[b] - counts[a] || a - b), rank = new Int16Array(palette.length); order.forEach((c, i) => { rank[c] = i; });
  const svgs = labels.map((L) => {
    const R = new Int16Array(W * H); for (let p = 0; p < W * H; p++) R[p] = L[p] >= 0 ? rank[L[p]] : -1;
    const present = new Uint8Array(palette.length); for (let p = 0; p < W * H; p++) if (R[p] >= 0) present[R[p]] = 1;
    let body = '';
    for (let i = 0; i < order.length; i++) {
      if (!present[i]) continue;
      let mask = new Uint8Array(W * H); for (let p = 0; p < W * H; p++) mask[p] = R[p] === i ? 1 : 0;
      for (let pass = 0; pass < 2; pass++) {
        const nx = mask.slice();
        for (let p = 0; p < W * H; p++) if (!mask[p] && R[p] > i) { const x = p % W; if ((x > 0 && mask[p - 1]) || (x < W - 1 && mask[p + 1]) || (p >= W && mask[p - W]) || (p < W * (H - 1) && mask[p + W])) nx[p] = 1; }
        mask = nx;
      }
      const d = contours(mask, W, H).filter((lp) => Math.abs(area(lp)) >= 2).map((lp) => loopPath(lp, W, H, o.smooth)).join('');
      if (d) body += `<path fill="${palette[order[i]]}" fill-rule="evenodd" d="${d}"/>`;
    }
    return `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 ${W} ${H}" width="${W}" height="${H}">${body}</svg>`;
  });
  if (!(o.fps >= 1 && o.fps <= 30)) throw new Error('fps 要在 1～30');
  const diff = (a, b) => { let n = 0; for (let p = 0; p < W * H; p++) if (a[p] !== b[p]) n++; return n / (W * H); };
  const steps = labels.slice(1).map((L, i) => diff(labels[i], L)), seam = diff(labels[labels.length - 1], labels[0]), stepMed = median(steps);
  if (steps.some((s) => s === 0)) warnings.push('有相鄰影格完全相同');
  if (seam > stepMed * 2.5) warnings.push(`循環接縫差異 ${seam.toFixed(3)} 明顯大於格間差異 ${stepMed.toFixed(3)}：最後一格接不回第一格（可用 order 做來回播放）`);
  const bytes = svgs.map((s) => s.length);
  return {
    frames: { loop: svgs },
    meta: { name: o.name, source: 'trace', version: TRACE_VERSION, viewBox: [W, H], anchor: scene ? [0.5, 0.5] : [0.5, +((H - pad) / H).toFixed(4)], fps: o.fps, frames: svgs.length,
      grid: [cols, rows], gridAuto: g.auto, matte, palette, bytes: { max: Math.max(...bytes), total: bytes.reduce((a, b) => a + b, 0) }, seam: +seam.toFixed(4), stepMedian: +stepMed.toFixed(4), warnings },
  };
}

/** 逐格 → 單檔動畫 SVG（預覽用；正式素材請用逐格 SVG 或 sheet） */
export function animSvg(frames, meta, scale = 2) {
  const [W, H] = meta.viewBox, n = frames.length, kt = frames.map((_, j) => +(j / n).toFixed(6)).join(';');
  const g = frames.map((s, i) => `<g display="${i ? 'none' : 'inline'}"><animate attributeName="display" values="${frames.map((_, j) => (j === i ? 'inline' : 'none')).join(';')}" keyTimes="${kt}" calcMode="discrete" dur="${+(n / meta.fps).toFixed(4)}s" repeatCount="indefinite"/>${s.replace(/^<svg[^>]*>|<\/svg>$/g, '')}</g>`).join('');
  return `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 ${W} ${H}" width="${W * scale}" height="${H * scale}">${g}</svg>`;
}
export function storyboardSvg(frames, meta, cols = Math.min(4, frames.length), gap = 6) {
  const [W, H] = meta.viewBox, rows = Math.ceil(frames.length / cols), TW = cols * (W + gap) + gap, TH = rows * (H + gap) + gap;
  const g = frames.map((s, i) => `<g transform="translate(${gap + (i % cols) * (W + gap)} ${gap + Math.floor(i / cols) * (H + gap)})">${s.replace(/^<svg[^>]*>|<\/svg>$/g, '')}</g>`).join('');
  return `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 ${TW} ${TH}" width="${TW}" height="${TH}">${g}</svg>`;
}

// ── CLI（node 專用；動態載入 node 模組，核心維持瀏覽器可用）──────────────────────────
const isMain = typeof process !== 'undefined' && process.argv?.[1] && import.meta.url === new URL(`file://${process.argv[1]}`).href;
if (isMain) {
  const fs = await import('node:fs'), path = (await import('node:path')).default, { execFileSync } = await import('node:child_process'), os = await import('node:os');
  const { decodePng, layout, sheetJson } = await import('./sheet.mjs'), { findChrome, pickEngine, rasterize } = await import('./raster.mjs');
  const { checkSecurity, checkWellFormed } = await import('./verify_svg.mjs');
  const a = process.argv.slice(2), opt = (k, d) => { const i = a.indexOf(`--${k}`); return i >= 0 ? a[i + 1] : d; }, has = (k) => a.includes(`--${k}`);
  const t0 = Date.now();
  if (opt('check')) {
    const dir = opt('check'), maxKb = Number(opt('max-kb', 128)), problems = [];
    if (!fs.existsSync(path.join(dir, 'manifest.json'))) { console.log(`❌ ${dir} 沒有 manifest.json —— 範圍是空的，不是通過`); process.exit(1); }
    const m = JSON.parse(fs.readFileSync(path.join(dir, 'manifest.json'), 'utf8'));
    if (m.source !== 'trace') problems.push('manifest.source 不是 trace');
    if (!m.files?.length) problems.push('manifest 沒有任何影格');
    for (const f of m.files ?? []) {
      const p = path.join(dir, f); if (!fs.existsSync(p)) { problems.push(`${f} 不存在`); continue; }
      const svg = fs.readFileSync(p, 'utf8');
      for (const e of [...checkSecurity(svg), ...checkWellFormed(svg)]) problems.push(`${f}：${e}`);
      if (!svg.includes(`viewBox="0 0 ${m.viewBox[0]} ${m.viewBox[1]}"`)) problems.push(`${f}：viewBox 與 manifest 不同（錨點會跳）`);
      if (!/<path /.test(svg)) problems.push(`${f}：沒有任何圖元（空白格）`);
      if (svg.length > maxKb * 1024) problems.push(`${f}：${(svg.length / 1024).toFixed(1)} KB > ${maxKb} KB → 降 --detail 或 --colors、加大 --smooth`);
    }
    problems.forEach((p) => console.log('❌', p));
    console.log(problems.length ? `${problems.length} 項問題` : `✅ ${m.files.length} 格通過（安全、結構、viewBox 一致、非空白、單格 ≤ ${maxKb} KB）`);
    process.exit(problems.length ? 1 : 0);
  }
  const image = opt('image'), out = opt('out');
  if (!image || !out) { console.error('用法：node trace.mjs --image <圖檔> --out <DIR> [--name n] [--cols c --rows r] [--fps 8] [--detail 240] [--colors 24] [--matte auto|key|none] [--erase x,y,w,h] [--order 1,2,…] [--sheet]｜--check <DIR>'); process.exit(2); }
  if (!fs.existsSync(image)) { console.error(`❌ 找不到圖：${image}`); process.exit(2); }
  const loadPng = (buf) => { const d = decodePng(buf), n = d.w * d.h, data = new Uint8Array(n * 4); if (d.bpp === 4) data.set(d.px); else for (let i = 0; i < n; i++) { data[i * 4] = d.px[i * 3]; data[i * 4 + 1] = d.px[i * 3 + 1]; data[i * 4 + 2] = d.px[i * 3 + 2]; data[i * 4 + 3] = 255; } return { w: d.w, h: d.h, data }; };
  let img;
  try { img = loadPng(fs.readFileSync(image)); }
  catch {                                                   // 不是 8-bit RGB(A) PNG（jpg／webp／調色盤 PNG…）→ 交給瀏覽器轉一次
    const chrome = findChrome(); if (!chrome) { console.error('⏭  這個格式需要 headless Chromium 轉成 PNG（設 ARK_SVGA_CHROME），或先自行轉成 8-bit RGB(A) PNG'); process.exit(3); }
    const tmp = fs.mkdtempSync(path.join(os.tmpdir(), 'svga-trace-')), html = path.join(tmp, 'p.html');
    fs.writeFileSync(html, `<!doctype html><html><body><pre id="r"></pre><script>const i=new Image();i.onload=()=>{const c=document.createElement('canvas');c.width=i.naturalWidth;c.height=i.naturalHeight;c.getContext('2d').drawImage(i,0,0);document.getElementById('r').textContent=c.toDataURL('image/png')};i.onerror=()=>{document.getElementById('r').textContent='ERR'};i.src=${JSON.stringify('file://' + path.resolve(image))};</script></body></html>`);
    const dom = execFileSync(chrome, ['--headless', '--no-sandbox', '--disable-gpu', '--allow-file-access-from-files', '--virtual-time-budget=15000', '--dump-dom', `file://${html}`], { encoding: 'utf8', timeout: 60000, maxBuffer: 256 * 1024 * 1024, stdio: ['ignore', 'pipe', 'ignore'] });
    const m = /<pre id="r">data:image\/png;base64,([^<]+)<\/pre>/.exec(dom); if (!m) { console.error('❌ 瀏覽器無法解碼這張圖'); process.exit(1); }
    img = loadPng(Buffer.from(m[1], 'base64'));
  }
  const num = (k) => (opt(k) === undefined ? undefined : Number(opt(k)));
  let r;
  try { r = traceStoryboard(img, Object.fromEntries(Object.entries({ name: opt('name'), cols: num('cols'), rows: num('rows'), fps: num('fps'), detail: num('detail'), colors: num('colors'), matte: opt('matte'), erase: opt('erase'), order: opt('order'), inset: num('inset'), tol: num('tol'), smooth: num('smooth'), palette: opt('palette') }).filter(([, v]) => v !== undefined))); }
  catch (e) { console.error('❌', e.message); process.exit(1); }
  const { frames, meta } = r, list = frames.loop, files = [];
  fs.mkdirSync(path.join(out, meta.name), { recursive: true });
  list.forEach((s, i) => { const f = `${meta.name}/loop_${i}.svg`; fs.writeFileSync(path.join(out, f), s); files.push(f); });
  fs.writeFileSync(path.join(out, 'anim.svg'), animSvg(list, meta)); fs.writeFileSync(path.join(out, 'storyboard.svg'), storyboardSvg(list, meta));
  fs.writeFileSync(path.join(out, 'preview.html'), `<!doctype html><html lang="zh-Hant"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>${meta.name}</title><style>:root{color-scheme:light dark}body{margin:0;min-height:100vh;display:grid;place-items:center;gap:16px;background:Canvas;color:CanvasText;font:14px system-ui,sans-serif}svg{max-width:92vw;height:auto}.s svg{max-width:96vw}</style></head><body><div>${animSvg(list, meta, 3)}</div><div class="s">${storyboardSvg(list, meta)}</div><p>${meta.name}｜${meta.frames} 格｜${meta.fps} FPS｜${meta.viewBox.join('×')}｜${meta.palette.length} 色｜單格最大 ${(meta.bytes.max / 1024).toFixed(1)} KB</p></body></html>`);
  let sheet = null;
  if (has('sheet')) {
    const pick = pickEngine(list); if (pick.skipped) { console.error(`⏭  --sheet：${pick.skipped} —— 向量檔已產出，sheet 跳過`); process.exitCode = 3; }
    else { const scale = Number(opt('scale', 2)), lay = layout(frames, meta); rasterize(lay, scale, path.join(out, `${meta.name}.png`), pick); const j = sheetJson(meta.name, lay, meta, scale); j.meta.version = TRACE_VERSION; j.meta.fps = meta.fps; fs.writeFileSync(path.join(out, `${meta.name}.json`), JSON.stringify(j, null, 1) + '\n'); sheet = `${meta.name}.json`; }
  }
  fs.writeFileSync(path.join(out, 'manifest.json'), JSON.stringify({ ...meta, files, sheet, ms: Date.now() - t0 }, null, 2) + '\n');
  meta.warnings.forEach((x) => console.log('⚠️ ', x));
  console.log(`✅ ${meta.name}：${meta.grid.join('×')} 格${meta.gridAuto ? '（自動偵測）' : ''}、${meta.matte === 'none' ? '場景' : '去背'}、${meta.frames} 格 ${meta.viewBox.join('×')}、${meta.palette.length} 色、單格最大 ${(meta.bytes.max / 1024).toFixed(1)} KB、${Date.now() - t0} ms → ${out}`);
}
