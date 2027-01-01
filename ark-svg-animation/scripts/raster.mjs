// raster.mjs —— 建置期（1.9.0）：排好版的 SVG 格 → 透明底 PNG。resvg 優先，headless Chromium 備援。
//
// 為什麼換：Chromium 每張圖都要啟動一次瀏覽器（約 0.5 秒），resvg 在同一個 process 內畫，快兩個數量級。
// 引擎：$ARK_SVGA_ENGINE＝auto（預設）｜resvg｜chrome。auto＝有 resvg 且內容它畫得對 → resvg，否則 Chromium。
// resvg 套件（選用、不進版控）：$ARK_SVGA_RESVG → 專案 node_modules → ~/.cache/ark-resvg。預設 wasm 版（見 loadResvg）。
//   安裝：npm i --prefix ~/.cache/ark-resvg @resvg/resvg-wasm@2.6.2
// 兩個引擎的邊緣抗鋸齒略有不同：同一批素材不要混用；要與舊圖逐像素一致時設 ARK_SVGA_ENGINE=chrome。
import { execFileSync } from 'node:child_process';
import { existsSync, mkdirSync, mkdtempSync, readFileSync, readdirSync, rmSync, writeFileSync } from 'node:fs';
import { createRequire } from 'node:module';
import { homedir, tmpdir } from 'node:os';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import zlib, { deflateSync, inflateSync } from 'node:zlib';

export const ENGINES = ['auto', 'resvg', 'chrome'];
export const INSTALL_HINT = '安裝 resvg（npm i --prefix ~/.cache/ark-resvg @resvg/resvg-wasm@2.6.2），或設 ARK_SVGA_CHROME／安裝 playwright chromium';

/** 找 headless Chromium；找不到回 null */
export function findChrome() {
  const env = process.env.ARK_SVGA_CHROME;
  if (env && existsSync(env)) return env;
  const base = path.join(homedir(), '.cache', 'ms-playwright');
  if (existsSync(base)) {
    for (const d of readdirSync(base).sort().reverse()) {
      for (const sub of ['chrome-linux/chrome-headless-shell', 'chrome-headless-shell-linux64/chrome-headless-shell', 'chrome-linux/chrome', 'chrome-linux64/chrome']) {
        const p = path.join(base, d, sub);
        if (existsSync(p)) return p;
      }
    }
  }
  for (const n of ['chromium', 'chromium-browser', 'google-chrome']) {
    try { const p = execFileSync('which', [n], { encoding: 'utf8', stdio: ['ignore', 'pipe', 'ignore'] }).trim(); if (p) return p; } catch { /* 沒有 */ }
  }
  return null;
}

// ── 最小 PNG 編碼（RGBA8）：逐列在 none／sub／up 中挑差值最小的 filter，不引第三方 ──
const CRC = Array.from({ length: 256 }, (_, n) => { let c = n; for (let k = 0; k < 8; k++) c = c & 1 ? 0xedb88320 ^ (c >>> 1) : c >>> 1; return c >>> 0; });
const crc32 = zlib.crc32 ?? ((b) => { let c = 0xffffffff; for (let i = 0; i < b.length; i++) c = CRC[(c ^ b[i]) & 0xff] ^ (c >>> 8); return (c ^ 0xffffffff) >>> 0; });   // node 22.2 起內建
const chunk = (type, data) => { const len = Buffer.alloc(4), crc = Buffer.alloc(4), td = Buffer.concat([Buffer.from(type, 'ascii'), data]); len.writeUInt32BE(data.length); crc.writeUInt32BE(crc32(td)); return Buffer.concat([len, td, crc]); };
export function encodePng(w, h, rgba) {
  const n = w * 4, raw = Buffer.alloc(h * (n + 1)), zero = Buffer.alloc(n);
  for (let y = 0; y < h; y++) {
    const row = rgba.subarray(y * n, (y + 1) * n), up = y ? rgba.subarray((y - 1) * n, y * n) : zero, out = raw.subarray(y * (n + 1) + 1, (y + 1) * (n + 1));
    if (row.equals(up)) { raw[y * (n + 1)] = 2; continue; }                     // 與上一列相同（含整列透明）→ 差值全 0
    let c0 = 0, c1 = 0, c2 = 0;
    for (let i = 0; i < n; i++) {
      const v = row[i], s = (v - (i >= 4 ? row[i - 4] : 0)) & 255, u = (v - up[i]) & 255;
      c0 += v > 127 ? 256 - v : v; c1 += s > 127 ? 256 - s : s; c2 += u > 127 ? 256 - u : u;
    }
    const f = c2 <= c1 && c2 <= c0 ? 2 : c1 <= c0 ? 1 : 0;
    raw[y * (n + 1)] = f;
    if (f === 0) row.copy(out); else if (f === 1) for (let i = 0; i < n; i++) out[i] = row[i] - (i >= 4 ? row[i - 4] : 0); else for (let i = 0; i < n; i++) out[i] = row[i] - up[i];
  }
  const ihdr = Buffer.alloc(13); ihdr.writeUInt32BE(w, 0); ihdr.writeUInt32BE(h, 4); ihdr[8] = 8; ihdr[9] = 6;
  return Buffer.concat([Buffer.from([0x89, 0x50, 0x4e, 0x47, 0x0d, 0x0a, 0x1a, 0x0a]), chunk('IHDR', ihdr), chunk('IDAT', deflateSync(raw)), chunk('IEND', Buffer.alloc(0))]);
}

// ── PNG 最小解碼（RGBA8、不交錯）：只為了驗「每格非空白」，不引第三方 ─────────
export function decodePng(buf) {
  if (buf.readUInt32BE(0) !== 0x89504e47) throw new Error('不是 PNG');
  let off = 8, w = 0, h = 0, ct = 0, depth = 0;
  const idat = [];
  while (off < buf.length) {
    const len = buf.readUInt32BE(off), type = buf.toString('ascii', off + 4, off + 8), data = buf.subarray(off + 8, off + 8 + len);
    if (type === 'IHDR') { w = data.readUInt32BE(0); h = data.readUInt32BE(4); depth = data[8]; ct = data[9]; if (data[12]) throw new Error('不支援交錯 PNG'); }
    if (type === 'IDAT') idat.push(data);
    off += 12 + len;
  }
  if (depth !== 8 || (ct !== 6 && ct !== 2)) throw new Error(`不支援的 PNG 格式（depth ${depth}、color ${ct}）`);
  const bpp = ct === 6 ? 4 : 3, stride = w * bpp, raw = inflateSync(Buffer.concat(idat)), px = Buffer.alloc(h * stride);
  for (let y = 0; y < h; y++) {
    const f = raw[y * (stride + 1)], src = raw.subarray(y * (stride + 1) + 1, (y + 1) * (stride + 1)), row = px.subarray(y * stride, (y + 1) * stride), prev = y ? px.subarray((y - 1) * stride, y * stride) : null;
    if (f === 0) src.copy(row);
    else if (f === 2) { if (prev) for (let i = 0; i < stride; i++) row[i] = src[i] + prev[i]; else src.copy(row); }
    else if (f === 1) { src.copy(row, 0, 0, bpp); for (let i = bpp; i < stride; i++) row[i] = src[i] + row[i - bpp]; }
    else for (let i = 0; i < stride; i++) {
      const a = i >= bpp ? row[i - bpp] : 0, b = prev ? prev[i] : 0, c = prev && i >= bpp ? prev[i - bpp] : 0;
      let v = src[i];
      if (f === 3) v += (a + b) >> 1;
      else if (f === 4) { const p = a + b - c, pa = Math.abs(p - a), pb = Math.abs(p - b), pc = Math.abs(p - c); v += pa <= pb && pa <= pc ? a : pb <= pc ? b : c; }
      else throw new Error(`PNG filter ${f} 不合法`);
      row[i] = v;
    }
  }
  return { w, h, bpp, px };
}

/**
 * 載入 resvg：{ Resvg, kind: 'wasm'|'native' }；沒有回 null。
 * 預設 wasm：輸出與原生版逐位元組相同，但 resvg 內部出錯時 wasm 是接得到的例外（→ 改用 Chromium），原生版會讓整個 node 中止。
 */
async function loadResvg() {
  const roots = process.env.ARK_SVGA_RESVG ? [process.env.ARK_SVGA_RESVG]
    : [path.dirname(fileURLToPath(import.meta.url)), process.cwd(), path.join(homedir(), '.cache', 'ark-resvg')];
  const reqs = roots.map((r) => createRequire(path.join(path.resolve(r), 'noop.js')));
  if (process.env.ARK_SVGA_RESVG_KIND === 'native') { for (const r of reqs) { try { return { Resvg: r('@resvg/resvg-js').Resvg, kind: 'native' }; } catch { /* 下一個 */ } } return null; }
  for (const r of reqs) {
    try {
      const m = r('@resvg/resvg-wasm');
      await m.initWasm(readFileSync(r.resolve('@resvg/resvg-wasm/index_bg.wasm')));
      return { Resvg: m.Resvg, kind: 'wasm' };
    } catch { /* 下一個 */ }
  }
  return null;
}
let resvg = process.env.ARK_SVGA_ENGINE === 'chrome' ? null : await loadResvg();
export const resvgKind = resvg?.kind ?? null;

// resvg 不載入字型、不執行 CSS 動畫與外部 HTML —— 這些內容會「安靜地少畫」，一律交給瀏覽器
const NEEDS_BROWSER = [
  [/<(text|tspan|textPath)\b/i, '<text>（要字型）'], [/<foreignObject\b/i, '<foreignObject>'], [/<(animate\w*|set)\b/i, 'SMIL 動畫'],
  [/@(import|font-face|keyframes|media|supports|layer)\b|\banimation\s*:/i, 'CSS 動畫／字型／條件規則'], [/\bvar\(|\bcalc\(/i, 'CSS var／calc'],
  [/(?:href|src)\s*=\s*["'](?!#|data:image\/(?:png|jpe?g|gif|webp);)[^"']+["']|url\(\s*["']?(?!#)[^)]/i, '外部或非點陣資源'],
  [/\b(backdrop-filter|mask-image|transform-box|transform-origin)\b/i, 'CSS 專屬屬性'],
];
/** 這段 SVG 只有瀏覽器畫得對的原因；都沒有回 null */
export const browserOnly = (svg) => NEEDS_BROWSER.find(([re]) => re.test(svg))?.[1] ?? null;

/**
 * 決定引擎。chrome 參數是舊介面：呼叫端明確給路徑 → 用 Chromium。
 * @returns {{engine:'resvg'|'chrome', chrome?:string, reason?:string} | {skipped:string}}
 */
export function pickEngine(svgs = [], { engine = process.env.ARK_SVGA_ENGINE || 'auto', chrome } = {}) {
  if (!ENGINES.includes(engine)) throw new Error(`引擎「${engine}」不存在 → 只能是 ${ENGINES.join('／')}`);
  let why = null;
  for (const s of svgs) if ((why = browserOnly(s))) break;
  if (engine === 'resvg') {
    if (!resvg) return { skipped: `指定 resvg 但沒有安裝 → ${INSTALL_HINT}` };
    if (why) throw new Error(`內容含 ${why}，resvg 會少畫 → 改用 ARK_SVGA_ENGINE=chrome 或先轉成 path`);
    return { engine: 'resvg', strict: true };
  }
  if (engine === 'auto' && !chrome && resvg && !why) return { engine: 'resvg' };
  const c = chrome ?? findChrome();
  if (c) return { engine: 'chrome', chrome: c, reason: why ?? undefined };
  return { skipped: why ? `內容含 ${why}，需要 headless Chromium（設 ARK_SVGA_CHROME 或安裝 playwright chromium）` : `沒有可用的轉圖引擎 → ${INSTALL_HINT}` };
}

/**
 * 一格 → 獨立的 <svg>，寬高一定是整數 w×h。
 *   fit：直接把寬高改成 w×h（等同 CSS width／height，依 preserveAspectRatio 置中）。
 *   否則維持原比例：寬高有小數（例 84.4）時把 viewBox 等比加大到整數格 —— 直接給小數，resvg 會把整張圖拉伸到整數像素，與瀏覽器差到 3%。
 */
function standalone(c) {
  return c.svg.replace(/^[\s\S]*?<svg\b([^>]*)>/, (_, at) => {
    const get = (k) => new RegExp(`\\s${k}="([^"]*)"`).exec(at)?.[1];
    const px = (v, d) => (/^[\d.]+(px)?$/.test(v ?? '') ? parseFloat(v) : d);
    const w = px(get('width'), c.w), h = px(get('height'), c.h), vb = get('viewBox')?.trim().split(/[\s,]+/).map(Number) ?? [0, 0, w, h];
    const rest = at.replace(/\s(width|height|viewBox)="[^"]*"/g, '');
    if (!c.fit && (w !== c.w || h !== c.h)) {
      const k = Math.min(w / vb[2], h / vb[3]), none = get('preserveAspectRatio') === 'none', kx = none ? w / vb[2] : k, ky = none ? h / vb[3] : k;
      const ox = none ? 0 : (w - vb[2] * k) / 2, oy = none ? 0 : (h - vb[3] * k) / 2;      // 原本的置中留白照算，再往右下補到整數格
      vb.splice(0, 4, vb[0] - ox / kx, vb[1] - oy / ky, c.w / kx, c.h / ky);
    }
    return `<svg${get('xmlns') ? '' : ' xmlns="http://www.w3.org/2000/svg"'}${rest} viewBox="${vb.join(' ')}" width="${c.w}" height="${c.h}">`;
  });
}

/**
 * 路徑的三次／二次曲線在極值點切開（形狀不變）。
 * resvg 用控制點外框算 objectBoundingBox 漸層的範圍，控制點遠在外形之外時整片顏色會偏（NEMO、BUTTERFLY 身體實測偏淡；2.7.0-alpha.2 仍未修）；
 * 切開後控制點外框＝實際外框，與瀏覽器一致。看不懂的路徑原樣返回。
 */
export function tightPath(d) {
  const tok = d.match(/[a-zA-Z]|[-+]?(?:\d+\.?\d*|\.\d+)(?:[eE][-+]?\d+)?/g);
  if (!tok || !/[CcSsQqTt]/.test(d)) return d;
  const ARGS = { M: 2, L: 2, H: 1, V: 1, C: 6, S: 4, Q: 4, T: 2, A: 7, Z: 0 }, f = (v) => String(Number(v.toFixed(4)));
  let i = 0, cmd = '', x = 0, y = 0, sx = 0, sy = 0, pc = null, pq = null, out = '', cut = false;
  /** 0<t<1 的極值點 */
  const roots = (p) => {
    const a = -p[0] + 3 * p[1] - 3 * p[2] + p[3], b = 2 * (p[0] - 2 * p[1] + p[2]), c = p[1] - p[0], ts = [];
    if (Math.abs(a) < 1e-9) { if (Math.abs(b) > 1e-9) ts.push(-c / b); } else { const q = b * b - 4 * a * c; if (q >= 0) ts.push((-b + Math.sqrt(q)) / (2 * a), (-b - Math.sqrt(q)) / (2 * a)); }
    return ts.filter((t) => t > 1e-3 && t < 1 - 1e-3);
  };
  const cubic = (X, Y) => {
    let t0 = 0;
    for (const t of [...new Set([...roots(X), ...roots(Y)])].sort((a, b) => a - b).concat(1)) {
      const u = (t - t0) / (1 - t0), mix = (a, b) => a + (b - a) * u, part = [];
      for (const P of [X, Y]) {
        const a = mix(P[0], P[1]), b = mix(P[1], P[2]), c = mix(P[2], P[3]), e = mix(a, b), g = mix(b, c), h = mix(e, g);
        part.push([a, e, h]);
        P.splice(0, 4, h, g, c, P[3]);
      }
      if (t < 1) cut = true;
      out += `C${[0, 1, 2].map((k) => `${f(part[0][k])},${f(part[1][k])}`).join(' ')}`;
      t0 = t;
    }
  };
  while (i < tok.length) {
    if (/[a-zA-Z]/.test(tok[i])) cmd = tok[i++]; else if (!cmd || /[Zz]/.test(cmd)) return d;
    const C = cmd.toUpperCase(), rel = cmd !== C, n = ARGS[C];
    if (n === undefined) return d;
    const v = tok.slice(i, i + n).map(Number);
    if (v.length < n || v.some(Number.isNaN)) return d;
    i += n;
    const ox = rel ? x : 0, oy = rel ? y : 0;
    if (C === 'Z') { out += 'Z'; x = sx; y = sy; pc = pq = null; continue; }
    if (C === 'A') { x = v[5] + ox; y = v[6] + oy; out += `A${v.slice(0, 5).join(' ')} ${f(x)} ${f(y)}`; pc = pq = null; continue; }
    if (C === 'H' || C === 'V') { if (C === 'H') x = v[0] + ox; else y = v[0] + oy; out += `L${f(x)},${f(y)}`; pc = pq = null; continue; }
    const P = []; for (let k = 0; k < n; k += 2) P.push([v[k] + ox, v[k + 1] + oy]);
    const e = P[P.length - 1];
    if (C === 'M' || C === 'L') {
      out += `${C}${f(e[0])},${f(e[1])}`; pc = pq = null;
      if (C === 'M') { [sx, sy] = e; cmd = rel ? 'l' : 'L'; }
    } else if (C === 'C' || C === 'S') {
      const c1 = C === 'C' ? P[0] : pc ? [2 * x - pc[0], 2 * y - pc[1]] : [x, y], c2 = P[P.length - 2];
      cubic([x, c1[0], c2[0], e[0]], [y, c1[1], c2[1], e[1]]); pc = c2; pq = null;
    } else {
      const q = C === 'Q' ? P[0] : pq ? [2 * x - pq[0], 2 * y - pq[1]] : [x, y], up = (a, b) => a + (b - a) * 2 / 3;
      cubic([x, up(x, q[0]), up(e[0], q[0]), e[0]], [y, up(y, q[1]), up(e[1], q[1]), e[1]]); pq = q; pc = null;
    }
    [x, y] = e;
  }
  return cut ? out : d;
}
const tighten = (svg) => (/<(linear|radial)Gradient\b/.test(svg) ? svg.replace(/(<path\b[^>]*?\sd=")([^"]*)"/g, (_, a, d) => `${a}${tightPath(d)}"`) : svg);

/** resvg 的 pixels 是預乘色 → 一般 RGBA（進位方式與它自己的 asPng 相同，省一次 PNG 編碼再解碼） */
export function pixelsOf(im) {
  const px = Buffer.from(im.pixels);
  for (let i = 3; i < px.length; i += 4) {
    const a = px[i];
    if (a === 0 || a === 255) continue;
    for (let c = i - 3; c < i; c++) px[c] = Math.min(255, Math.floor(px[c] / (a / 255) + 0.5));
  }
  return { w: im.width, h: im.height, px };
}

/** 逐格畫、拼進大圖。不用巢狀 <svg> 一次畫：圖形整個落在畫布外的裁切群組會讓 resvg 2.6.2 崩潰（win_banner 最後一格實測） */
function rasterResvg(lay, scale) {
  const W = Math.round(lay.width * scale), H = Math.round(lay.height * scale), px = Buffer.alloc(W * H * 4);
  for (const c of lay.cells) {
    const img = pixelsOf(new resvg.Resvg(tighten(standalone(c)), { fitTo: { mode: 'zoom', value: scale }, font: { loadSystemFonts: false } }).render());
    const x0 = Math.round(c.x * scale), y0 = Math.round(c.y * scale), w = Math.min(img.w, Math.round(c.w * scale), W - x0), h = Math.min(img.h, Math.round(c.h * scale), H - y0);
    for (let y = 0; y < h; y++) img.px.copy(px, ((y0 + y) * W + x0) * 4, y * img.w * 4, (y * img.w + w) * 4);
  }
  return encodePng(W, H, px);
}

/**
 * 畫一張圖。lay＝{ width, height, cells:[{ x, y, w, h, svg, fit? }] }；fit＝把 SVG 撐到 w×h（否則用它自己的寬高）。
 * pick＝pickEngine 的結果；resvg 中途出錯且不是指定 resvg → 印一行說明，改用 Chromium（本行程之後都用 Chromium）。
 * @returns {'resvg'|'chrome'} 實際用的引擎（同時寫回 pick.engine）
 */
export function rasterize(lay, scale, png, pick) {
  mkdirSync(path.dirname(path.resolve(png)), { recursive: true });
  if (pick.engine === 'resvg') {
    try {
      if (!resvg) throw new Error('resvg 先前已出錯');
      writeFileSync(png, rasterResvg(lay, scale));
      return 'resvg';
    } catch (e) {
      if (e instanceof WebAssembly.RuntimeError) resvg = null;       // wasm 實例已不可信
      const chrome = pick.strict ? null : findChrome();
      if (!chrome) throw new Error(`resvg 畫不出這張圖（${e.message ?? e}）→ 設 ARK_SVGA_CHROME 或安裝 playwright chromium 改用瀏覽器`);
      console.error(`⚠️  resvg 畫不出這張圖（${e.message ?? e}），改用 Chromium`);
      pick.engine = 'chrome'; pick.chrome = chrome;
    }
  }
  const tmp = mkdtempSync(path.join(tmpdir(), 'svga-sheet-')), html = path.join(tmp, 'sheet.html');
  const body = lay.cells.map((c, i) => `<div${c.fit ? ` class="f${i}"` : ''} style="position:absolute;left:${c.x}px;top:${c.y}px;width:${c.w}px;height:${c.h}px">${c.svg}</div>`).join('');
  const fit = lay.cells.map((c, i) => (c.fit ? `.f${i}>svg{width:${c.w}px;height:${c.h}px}` : '')).join('');
  writeFileSync(html, `<!doctype html><html><head><meta charset="utf-8"><style>html,body{margin:0;padding:0;background:transparent;overflow:hidden}svg{display:block}${fit}</style></head><body>${body}</body></html>`);
  try {
    execFileSync(pick.chrome, ['--headless', '--no-sandbox', '--disable-gpu', '--hide-scrollbars', '--default-background-color=00000000',
      `--force-device-scale-factor=${scale}`, `--window-size=${lay.width},${lay.height}`, `--screenshot=${path.resolve(png)}`, `file://${html}`], { stdio: 'ignore', timeout: 60000 });
  } finally { rmSync(tmp, { recursive: true, force: true }); }
  return 'chrome';
}
